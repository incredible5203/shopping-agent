"""Control-side result reuse for run_paired_historical.py (R17).

Every historical run records, per side and invocation, what the child process
actually read (`<stem>.reads.json`): files opened for reading, directory
listings, stat/existence probes, imported module names and environment
variables, each bound to its
state at the end of the invocation (file SHA-256, listing digest, kind/size,
value digest). Paths are normalized to `tree:` (the side's private/oro tree),
`public:` (the public reference) or `abs:` (anything else, e.g. the standard
library and the test dependencies). Directory listings made by the import
system are bound only on the entries whose name could resolve a component of
an imported module name (so adding an unrelated test file does not invalidate
a driver that imports from tests/); all other listings are bound in full. Run
products (the run's scratch, trace
and output files) are not inputs. Environment values are stored only as
SHA-256 digests (never the values).

`--control-results RUN` reuses RUN's control side for an invocation only if:

* global bindings are equal: control commit, artifact binding, the six control
  source digests, the child wrapper, tracer and historical quarantine snapshot
  digests, the read-recording format, the interpreter (version, executable
  path and SHA-256), C-level environment (locale/TZ/Python flags/PATH/HOME
  digests) and ORO_PARITY_ARTIFACTS mode. Any mismatch disables reuse for the
  whole run (every control side runs fresh);
* the invocation key is equal (script, argv, job environment) and so are the
  original and executed (adapted) driver digests;
* the source control side completed (no timeout, complete trace) within the
  new run's effective timeout (elapsed <= REUSE_MAX_FRACTION x timeout), its
  read record is complete and no fork happened. A source run with a generous
  timeout can therefore serve runs with any timeout at least as long as each
  invocation's recorded elapsed time;
* the driver is not in control-reuse-exclusions.json (drivers that timed out
  or were not reproducible in the R17 null runs);
* every recorded read has the same state in the new control tree, and every
  recorded environment variable has the same normalized value digest (all
  variables, if the invocation iterated the environment).

Otherwise the control side runs fresh. Exit status and console text are never
success criteria; reuse only replaces re-executing identical inputs.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat as _stat
import sys

READS_FORMAT = 2
REUSE_MAX_FRACTION = 1.0
C_ENV_KEYS = ("LANG", "LANGUAGE", "LC_ALL", "LC_CTYPE", "LC_COLLATE", "LC_NUMERIC", "LC_TIME", "LC_MESSAGES", "LC_MONETARY",
              "TZ", "PATH", "HOME", "PYTHONIOENCODING", "PYTHONUTF8", "PYTHONWARNINGS", "PYTHONSAFEPATH", "PYTHONOPTIMIZE",
              "PYTHONNOUSERSITE", "PYTHONUSERBASE", "PYTHONHOME", "PYTHONPLATLIBDIR", "PYTHONDEVMODE", "PYTHONINTMAXSTRDIGITS")
# Tool-internal variables whose values name this run's own files; bound globally instead.
TOOL_ENV = ("PAIRED_TRACE_OUT", "PAIRED_READS_OUT", "PAIRED_HISTORICAL_CHILD")
SKIP_PREFIXES = ("/proc/", "/dev/", "/sys/")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def text_sha(value: str | None) -> str | None:
    return None if value is None else sha(value.encode("utf-8", "surrogateescape"))


def interpreter() -> dict:
    executable = os.path.realpath(sys.executable)
    return {"version": sys.version, "executable": executable, "executable_sha256": sha(Path(executable).read_bytes())}


def c_environment(env=None) -> dict:
    env = os.environ if env is None else env
    return {key: text_sha(env.get(key)) for key in C_ENV_KEYS}


def global_bindings(manifest: dict) -> dict:
    hist = manifest["historical"]
    return {
        "control_commit": manifest["control_commit"],
        "control_artifact_commit": manifest["control_binding"].get("artifact_commit"),
        "control_sources": {path: row["sha256"] for path, row in manifest["trees"]["control"]["sources"].items()},
        "paired_child_sha256": hist["paired_child_sha256"],
        "historical_child_sha256": hist["historical_child_sha256"],
        "tracer_sha256": manifest["tool_sha256"]["paired_tracer.py"],
        "reads_format": manifest.get("reads_format"),
        "interpreter": manifest.get("interpreter"),
        "c_environment": manifest.get("c_environment"),
        "parity_artifacts_mode": manifest["environment"]["ORO_PARITY_ARTIFACTS"],
    }


class Locator:
    """Maps absolute paths of one side's run to normalized keys and back."""

    def __init__(self, root: Path, work: Path, output: Path, public_real: Path):
        self.root = str(root)
        self.public_link = str(root.parents[1] / "public/oro")
        self.public_real = os.path.realpath(public_real)
        self.excluded = (str(work), str(output))

    @staticmethod
    def _under(path: str, base: str) -> bool:
        return path == base or path.startswith(base + os.sep)

    def key(self, path: str) -> str | None:
        for base, prefix in ((self.root, "tree:"), (self.public_link, "public:"), (self.public_real, "public:")):
            if self._under(path, base):
                return prefix + os.path.relpath(path, base)
        if any(self._under(path, base) for base in self.excluded) or path.startswith(SKIP_PREFIXES):
            return None
        return "abs:" + path

    def path(self, key: str) -> str:
        prefix, _, rest = key.partition(":")
        if prefix == "tree":
            return os.path.normpath(os.path.join(self.root, rest))
        if prefix == "public":
            return os.path.normpath(os.path.join(self.public_link, rest))
        return rest

    def normalize_value(self, value: str, extra: dict) -> str:
        for needle, label in [*extra.items(), (self.root, "{root}"), (self.public_link, "{public}"),
                              (self.public_real, "{public}"), (self.excluded[0], "{work}"), (self.excluded[1], "{output}")]:
            value = value.replace(needle, label)
        return value


def file_state(path: str) -> str:
    try:
        info = os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        return "missing"
    except OSError as error:
        return "error:" + type(error).__name__
    if _stat.S_ISDIR(info.st_mode):
        return "dir"
    if not _stat.S_ISREG(info.st_mode):
        return "other"
    try:
        return "file:" + sha(Path(path).read_bytes())
    except OSError as error:
        return "error:" + type(error).__name__


def listing_state(path: str) -> str:
    try:
        return "listing:" + sha(json.dumps(sorted(os.listdir(path))).encode("utf-8", "surrogateescape"))
    except (FileNotFoundError, NotADirectoryError):
        return "missing"
    except OSError as error:
        return "error:" + type(error).__name__


def import_listing_state(path: str, names: frozenset) -> str:
    """Entries of an import-path directory that could resolve any requested module name component."""
    try:
        entries = os.listdir(path)
    except (FileNotFoundError, NotADirectoryError):
        return "missing"
    except OSError as error:
        return "error:" + type(error).__name__
    relevant = sorted(entry for entry in entries if entry.split(".", 1)[0] in names)
    return "imports:" + sha(json.dumps(relevant).encode("utf-8", "surrogateescape"))


def stat_state(path: str) -> str:
    try:
        info = os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        return "dangling" if os.path.islink(path) else "missing"
    except OSError as error:
        return "error:" + type(error).__name__
    if _stat.S_ISDIR(info.st_mode):
        return "dir"
    if _stat.S_ISREG(info.st_mode):
        return "file:%d" % info.st_size
    return "other"


STATES = {"opened": file_state, "listed": listing_state, "stat": stat_state}


class StateCache:
    """Caches states of `abs:` keys (outside the trees) within one run."""

    def __init__(self):
        self.values = {}

    def state(self, kind: str, key: str, locator: Locator, names: frozenset = frozenset()) -> str:
        compute = (lambda path: import_listing_state(path, names)) if kind == "import_listed" else STATES[kind]
        if key.startswith("abs:") and kind != "import_listed":
            cached = self.values.get((kind, key))
            if cached is None:
                cached = self.values[(kind, key)] = compute(locator.path(key))
            return cached
        return compute(locator.path(key))


def module_components(imported) -> frozenset:
    return frozenset(part for name in imported for part in name.split("."))


def normalized_env(job_env: dict, locator: Locator, extra: dict) -> dict:
    return {key: text_sha(locator.normalize_value(value, extra)) for key, value in job_env.items() if key not in TOOL_ENV}


def bind_reads(raw: dict, locator: Locator, job_env: dict, extra: dict, cache: StateCache) -> dict:
    """Normalize and bind one child's raw read record (absolute paths, env values) to states/digests."""
    bound = {"format": READS_FORMAT, "complete": bool(raw.get("complete")), "forked": bool(raw.get("forked")),
             "env_iterated": bool(raw.get("env_iterated")), "unbound_paths": 0,
             "imported": sorted(raw.get("imported", []))}
    names = module_components(bound["imported"])
    for kind in ("opened", "listed", "import_listed", "stat"):
        rows = {}
        for path in raw.get(kind, []):
            key = locator.key(path)
            if key is None:
                bound["unbound_paths"] += 1
                continue
            rows[key] = cache.state(kind, key, locator, names)
        bound[kind] = dict(sorted(rows.items()))
    env = {}
    for key, value in raw.get("env", {}).items():
        if key in TOOL_ENV:
            continue
        env[key] = None if value is None else text_sha(locator.normalize_value(value, extra))
    bound["env"] = dict(sorted(env.items()))
    if bound["env_iterated"]:
        bound["env_all"] = normalized_env(job_env, locator, extra)
    return bound


def verify_reads(bound: dict, locator: Locator, job_env: dict, extra: dict, cache: StateCache):
    """Return None if every recorded input has the same state now, else a short reason."""
    if bound.get("format") != READS_FORMAT:
        return "reads_format"
    if not bound.get("complete"):
        return "reads_incomplete"
    if bound.get("forked"):
        return "forked_process"
    names = module_components(bound.get("imported", []))
    for kind in ("opened", "listed", "import_listed", "stat"):
        for key, state in bound.get(kind, {}).items():
            if cache.state(kind, key, locator, names) != state:
                return "input_changed:%s:%s" % (kind, key)
    now = normalized_env(job_env, locator, extra)
    for key, digest in bound.get("env", {}).items():
        if now.get(key) != digest:
            return "env_changed:" + key
    if bound.get("env_iterated") and bound.get("env_all") != now:
        changed = sorted(k for k in set(now) | set(bound.get("env_all", {})) if now.get(k) != bound["env_all"].get(k))
        return "env_changed_iterated:" + ",".join(changed[:5])
    return None
