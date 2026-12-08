"""Run one historical driver invocation inside a paired tree, traced.

Usage: python paired_replays/historical_paired_child.py SCRIPT [ARGS...]
Environment: ORO_PAIRED_ROOT (this tree), PAIRED_HISTORICAL_CHILD (run-start
snapshot of notes/six-candidate-r15-remediation/historical_child.py),
PAIRED_TRACE_OUT (exclusive trace file), PAIRED_TRACE_ROOTS.

The quarantine is the unmodified R15 `historical_child.main()`: its module-level
ROOT and ARCHIVE are rebound to this tree before `main()` reads them, so the
same write/network/process/winner-source/restorer guards and immutable Git
control aliases apply to the tree (whose Git repository reads real objects via
alternates). One additional audit hook also blocks opening winner sources by
their real path, which could otherwise bypass the tree-relative check.

The trace handle is opened before any quarantine hook, so recording never
needs a new write. SIGTERM (sent by the runner at its timeout) writes the
episodes captured so far, flagged partial, then exits with status 124.
"""
import importlib.util
import json
import os
from pathlib import Path
import signal
import sys

HERE = Path(__file__).resolve().parent
TREE = HERE.parent
assert Path(os.environ["ORO_PAIRED_ROOT"]).resolve() == TREE, "ORO_PAIRED_ROOT must name this tree"
sys.path.insert(0, str(HERE))
import paired_tracer as tracer

OUT = open(os.environ["PAIRED_TRACE_OUT"], "x", encoding="utf-8")
# R17 control reuse: record what this invocation read (files opened for reading,
# directory listings, stat/existence probes, environment variables) so a later
# run can reuse this side's result only if every input it actually read is
# byte-identical. The handle is opened before any quarantine hook.
READS_OUT = open(os.environ["PAIRED_READS_OUT"], "x", encoding="utf-8") if os.environ.get("PAIRED_READS_OUT") else None
READS = {"opened": set(), "listed": set(), "import_listed": set(), "imported": set(), "stat": set(), "env": {},
         "env_iterated": False, "forked": False}
_IMPORT_FRAMES = ("<frozen importlib._bootstrap_external>", "<frozen importlib._bootstrap>", "<frozen zipimport>")


def _abspath(value):
    try:
        return os.path.abspath(os.fsdecode(value))
    except (TypeError, ValueError):
        return None


def _read_recorder(event, args):
    if event == "open":
        path, mode, flags = (tuple(args) + (None, None))[:3]
        if isinstance(path, int):
            return
        writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or \
                  (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC))
        if not writing:
            path = _abspath(path)
            if path:
                READS["opened"].add(path)
    elif event == "import":
        if args and isinstance(args[0], str):
            READS["imported"].add(args[0])
    elif event in ("os.listdir", "os.scandir"):
        target = args[0] if args else None
        if isinstance(target, int):
            return
        path = _abspath("." if target is None else target)
        if path:
            # Listings made by the import system (FileFinder caches) are bound only on the
            # entries that could resolve a requested module name (see control_reuse.py).
            caller = sys._getframe(1)
            READS["import_listed" if caller.f_code.co_filename in _IMPORT_FRAMES else "listed"].add(path)


if READS_OUT is not None:
    sys.addaudithook(_read_recorder)
    os.register_at_fork(before=lambda: READS.__setitem__("forked", True))
    _stat, _lstat = os.stat, os.lstat

    def _recorded(original):
        def wrapper(path, *args, **kwargs):
            if not isinstance(path, int) and kwargs.get("dir_fd") is None:
                absolute = _abspath(path)
                if absolute:
                    READS["stat"].add(absolute)
            return original(path, *args, **kwargs)
        wrapper.__name__, wrapper.__doc__ = original.__name__, original.__doc__
        return wrapper

    os.stat, os.lstat = _recorded(_stat), _recorded(_lstat)
    # Keep os.supports_* membership semantics (shutil/pathlib consult these sets).
    for _set_name in ("supports_dir_fd", "supports_fd", "supports_follow_symlinks", "supports_effective_ids"):
        _set = getattr(os, _set_name, None)
        if isinstance(_set, set):
            if _stat in _set:
                _set.add(os.stat)
            if _lstat in _set:
                _set.add(os.lstat)
    _env_getitem, _env_iter = os._Environ.__getitem__, os._Environ.__iter__

    def _env_read(self, key):
        try:
            value = _env_getitem(self, key)
        except KeyError:
            READS["env"].setdefault(os.fsdecode(key), None)
            raise
        READS["env"].setdefault(os.fsdecode(key), os.fsdecode(value))
        return value

    def _env_iterate(self):
        READS["env_iterated"] = True
        return _env_iter(self)

    os._Environ.__getitem__, os._Environ.__iter__ = _env_read, _env_iterate


def emit_reads(complete):
    if READS_OUT is None or READS_OUT.closed:
        return
    json.dump({"complete": complete, "forked": READS["forked"], "env_iterated": READS["env_iterated"],
               "opened": sorted(READS["opened"]), "listed": sorted(READS["listed"]), "stat": sorted(READS["stat"]),
               "import_listed": sorted(READS["import_listed"]), "imported": sorted(READS["imported"]),
               "env": dict(sorted(READS["env"].items()))}, READS_OUT, sort_keys=True)
    READS_OUT.write("\n")
    READS_OUT.close()
spec = importlib.util.spec_from_file_location("r15_historical_child_snapshot", os.environ["PAIRED_HISTORICAL_CHILD"])
child = importlib.util.module_from_spec(spec)
spec.loader.exec_module(child)
child.ROOT = TREE
# R16: the archive root is per invocation (review-evidence or the zero-score analysis root).
child.ARCHIVE = Path(os.environ.get("PAIRED_HISTORICAL_ARCHIVE", str(TREE / "notes/review-evidence"))).resolve()
assert child.ARCHIVE.is_relative_to(TREE), "archive root must lie inside this tree"
tracer.install(os.environ["PAIRED_TRACE_ROOTS"].split(os.pathsep), str(TREE))
REAL_WINNERS = os.path.realpath(TREE / "winners")
ORIGINAL_PID = os.getpid()
# Use the snapshot child's own winner-source label so outcome() classifies it as a blocked effect.
import re as _re
WINNER_LABEL = _re.search(r"R\d+_REPLAY_BLOCKED_WINNER_SOURCE", Path(os.environ["PAIRED_HISTORICAL_CHILD"]).read_text()).group(0)
_EMITTED = []


_WORKER_EMITTED = []


def worker_emit():
    """Forked worker (e.g. a multiprocessing pool member being terminated): append its own episodes.

    One os.write of one JSON line on the inherited descriptor; never the main record.
    """
    if os.getpid() == ORIGINAL_PID or os.getpid() in _WORKER_EMITTED:
        return
    _WORKER_EMITTED.append(os.getpid())
    own = [episode for episode in tracer.drain() if episode.get("pid") == os.getpid()]
    for case in tracer.CASES:
        own.extend(episode for episode in case["episodes"] if episode.get("pid") == os.getpid())
    if own:
        line = json.dumps({"status": "worker", "pid": os.getpid(), "episodes": own}, sort_keys=True, ensure_ascii=False) + "\n"
        os.write(OUT.fileno(), line.encode("utf-8"))


def emit(status, code=None):
    if os.getpid() != ORIGINAL_PID:
        return
    if _EMITTED:
        return
    _EMITTED.append(status)
    # R17: include episodes already grouped by tracer.mark() (labelled cases) before the final drain.
    labels, episodes = [], []
    for case in tracer.CASES:
        mine = [episode for episode in case["episodes"] if episode.get("pid") in (None, ORIGINAL_PID)]
        labels.extend([case["label"]] * len(mine))
        episodes.extend(mine)
    tail = [episode for episode in tracer.drain() if episode.get("pid") in (None, ORIGINAL_PID)]
    labels.extend(["<unmarked>"] * len(tail))
    episodes.extend(tail)
    json.dump({"status": status, "returncode": code, "episodes": episodes, "case_labels": labels, "late_calls": tracer.take_late(),
               "instrumented_methods": sorted(set(tracer.INSTRUMENTED))}, OUT, sort_keys=True, ensure_ascii=False)
    OUT.write("\n")
    OUT.flush()


def on_term(signum, frame):
    if os.getpid() != ORIGINAL_PID:
        worker_emit()
        os._exit(0)
    emit("partial_timeout", 124)
    emit_reads(False)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(124)


def real_winner_guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.path.realpath(os.fsdecode(args[0]))
        if path.endswith(".py") and (path + os.sep).startswith(REAL_WINNERS + os.sep):
            raise PermissionError(WINNER_LABEL)


if any("{scratch}" in value for value in sys.argv[2:]) or os.environ.get("PAIRED_CWD") == "scratch":
    # R17: a recorded argv may name an output inside the quarantine's own scratch
    # (e.g. grid30.py "Writes JSONL to scratch"). Pre-create that scratch exactly as
    # historical_child.main() would and hand the same directory to its mkdtemp call.
    import tempfile as _tempfile
    _original_mkdtemp = _tempfile.mkdtemp
    _scratch = _original_mkdtemp(prefix="oro-paired-historical-", dir=os.environ.get("ORO_REPLAY_TEMP_PARENT"))
    _handed = []

    def _mkdtemp(*args, **kwargs):
        if not _handed:
            _handed.append(True)
            return _scratch
        return _original_mkdtemp(*args, **kwargs)
    _tempfile.mkdtemp = _mkdtemp
    sys.argv[2:] = [value.replace("{scratch}", _scratch) for value in sys.argv[2:]]
    if os.environ.get("PAIRED_CWD") == "scratch":
        # R18: drivers that write their results relative to the working directory run with
        # cwd = the quarantine's own scratch (argv-recovery.json env PAIRED_CWD=scratch). The
        # quarantine changes to the script's folder just before runpy, so change afterwards.
        import runpy as _runpy
        _run_path = _runpy.run_path

        def _run_path_in_scratch(*args, **kwargs):
            os.chdir(_scratch)
            return _run_path(*args, **kwargs)
        _runpy.run_path = _run_path_in_scratch

import multiprocessing.util as _mp_util


class _WorkerHook:
    """Anchor for multiprocessing.util.register_after_fork (needs a live weak-referenceable object)."""


_WORKER_HOOK = _WorkerHook()


def _register_worker_finalizer(_anchor):
    # Process._bootstrap clears the finalizer registry in a new worker and then runs
    # after-fork callbacks, so the exit finalizer must be registered here; it runs in
    # util._exit_function() when the worker exits normally. SIGTERM uses on_term.
    _mp_util.Finalize(None, worker_emit, exitpriority=100)


_mp_util.register_after_fork(_WORKER_HOOK, _register_worker_finalizer)

if os.environ.get("PAIRED_SERIAL_POOL") == "1":
    # R17: forked pool workers cannot be traced reliably. For the recorded
    # multiprocessing drivers only, run pool jobs serially in this process (same
    # jobs and results; map/starmap keep order, imap_unordered yields in order).
    import multiprocessing as _mp
    import multiprocessing.context as _mp_context

    class _Result:
        def __init__(self, value):
            self._value = value

        def get(self, timeout=None):
            return self._value

        def wait(self, timeout=None):
            return None

        def ready(self):
            return True

        def successful(self):
            return True

    class SerialPool:
        def __init__(self, processes=None, initializer=None, initargs=(), *args, **kwargs):
            if initializer:
                initializer(*initargs)

        def map(self, func, iterable, chunksize=None):
            return [func(item) for item in iterable]

        def imap(self, func, iterable, chunksize=1):
            return iter([func(item) for item in iterable])

        imap_unordered = imap

        def starmap(self, func, iterable, chunksize=None):
            return [func(*item) for item in iterable]

        def apply(self, func, args=(), kwds=None):
            return func(*args, **(kwds or {}))

        def apply_async(self, func, args=(), kwds=None, callback=None, error_callback=None):
            value = func(*args, **(kwds or {}))
            if callback:
                callback(value)
            return _Result(value)

        def map_async(self, func, iterable, chunksize=None, callback=None, error_callback=None):
            value = self.map(func, iterable)
            if callback:
                callback(value)
            return _Result(value)

        def close(self):
            return None

        def join(self):
            return None

        def terminate(self):
            return None

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    _mp.Pool = SerialPool
    _mp_context.BaseContext.Pool = lambda self, *args, **kwargs: SerialPool(*args, **kwargs)
signal.signal(signal.SIGTERM, on_term)
sys.addaudithook(real_winner_guard)
code = 1
try:
    code = child.main()
finally:
    emit("complete", code)
    if os.getpid() == ORIGINAL_PID:
        emit_reads(True)
raise SystemExit(code)
