"""Run one published private probe with read-only archive and network guards.

This diagnostic runner does not turn a process exit into a shopper verdict.
Only immutable private Git controls may be exported. Winner agents, aggregate
restorers and historical output directories are never execution targets.
"""
from __future__ import annotations

import builtins
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[3]  # R18: copy in paired/ (rebound to the tree by the paired child)
ARCHIVE = ROOT / "notes/review-evidence"


def main() -> int:
    script = Path(sys.argv[1]).resolve()
    arguments = sys.argv[2:]
    assert script.is_relative_to(ARCHIVE) and script.suffix == ".py"
    assert not any(word in script.name.lower() for word in ("restore", "rerun_all"))
    scratch = Path(tempfile.mkdtemp(prefix="oro-r18-historical-",
                                    dir=os.environ.get("ORO_REPLAY_TEMP_PARENT")))
    temporary = scratch / "temporary"
    results = scratch / "results"
    temporary.mkdir()
    results.mkdir()
    # Historical fixtures may legitimately export private Git controls or
    # request their own result directory. Keep both inside the existing guard.
    # tempfile already cached the parent while creating scratch, so changing
    # only TMPDIR would not change its actual subsequent write destination.
    tempfile.tempdir = str(temporary)
    os.environ["TMPDIR"] = str(temporary)
    os.environ["PROBE_RESULTS_DIR"] = str(results)
    aliases = {}
    controls = []
    for shell in sorted((ARCHIVE / "kevin-probes").rglob("restore_old_agents.sh")):
        # Parse declarations; the shell file and its commands are never run.
        for revision, source, destination in re.findall(
                r'^git_show\s+([0-9a-f]{7,40}):([^\s]+)\s+"\$HERE/([^"\n]+)"',
                shell.read_text(), re.M):
            assert source.startswith("implementations/") and source.endswith(("/agent.py", "/alternate.py"))
            spec = revision + ":" + source
            data = subprocess.check_output(["git", "-C", str(ROOT), "show", spec])
            folder = scratch / "controls" / hashlib.sha256(spec.encode()).hexdigest()
            folder.mkdir(parents=True, exist_ok=True)
            canonical = folder / Path(source).name
            canonical.write_bytes(data)
            alias = (shell.parent / destination).resolve()
            aliases[str(alias)] = str(canonical)
            controls.append({"alias": str(alias.relative_to(ROOT)), "git_object": spec,
                             "canonical_name": canonical.name, "sha256": hashlib.sha256(data).hexdigest()})

    original_open = builtins.open
    original_io_open = io.open
    original_exists = Path.exists
    original_stat = Path.stat
    original_spec = importlib.util.spec_from_file_location

    def remap(file):
        if isinstance(file, (str, bytes, os.PathLike)):
            # abspath avoids Path.resolve calling the patched stat recursively.
            key = os.path.abspath(os.fsdecode(file))
            return aliases.get(key, file)
        return file

    def guarded_open(file, *args, **kwargs):
        return original_open(remap(file), *args, **kwargs)

    def guarded_io_open(file, *args, **kwargs):
        return original_io_open(remap(file), *args, **kwargs)

    def guarded_exists(path):
        return original_exists(Path(remap(path)))

    def guarded_stat(path, *args, **kwargs):
        return original_stat(Path(remap(path)), *args, **kwargs)

    def guarded_spec(name, location, *args, **kwargs):
        return original_spec(name, remap(location), *args, **kwargs)

    def permitted_write(path):
        if isinstance(path, int):
            return path in (1, 2)
        return Path(os.path.abspath(os.fsdecode(path))).is_relative_to(scratch)

    def audit(event, args):
        if event == "open":
            filename, mode, flags = args
            writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)))
            if writing and not permitted_write(filename):
                raise PermissionError("R18_REPLAY_BLOCKED_WRITE: " + str(filename))
            if isinstance(filename, (str, bytes, os.PathLike)):
                path = Path(os.path.abspath(os.fsdecode(filename)))
                if path.is_relative_to(ROOT / "winners") and path.suffix == ".py":
                    raise PermissionError("R18_REPLAY_BLOCKED_WINNER_SOURCE")
        elif event.startswith("socket.") and event not in ("socket.__new__", "socket.gethostname"):
            raise PermissionError("R18_REPLAY_BLOCKED_NETWORK: " + event)
        elif event == "subprocess.Popen":
            _executable, command, cwd, _env = args
            allowed = isinstance(command, (list, tuple)) and command and Path(command[0]).name == "git"
            if allowed:
                rest = list(command[1:])
                if rest[:1] == ["-c"]:
                    allowed = len(rest) > 1 and rest[1] == "safe.directory=" + str(ROOT)
                    rest = rest[2:]
                if rest[:1] == ["-C"]:
                    allowed = allowed and len(rest) > 1 and Path(rest[1]).resolve() == ROOT
                    rest = rest[2:]
                else:
                    allowed = allowed and Path(cwd or os.getcwd()).resolve() == ROOT
                allowed = allowed and len(rest) == 2 and rest[0] == "show" and re.fullmatch(
                    r"[0-9a-f]{7,40}:(?:implementations/[a-z_]+/(?:agent|alternate)\.py|miners/[a-z0-9_]+/agent(?:_v1)?\.py)", str(rest[-1]))
            if not allowed:
                raise PermissionError("R18_REPLAY_BLOCKED_PROCESS: " + repr(command))
        elif event in ("os.remove", "os.rmdir", "os.mkdir", "os.chmod", "os.chown", "os.truncate"):
            if not permitted_write(args[0]):
                raise PermissionError("R18_REPLAY_BLOCKED_MUTATION: " + event + " " + str(args[0]))
        elif event in ("os.rename", "os.link", "os.symlink"):
            if not all(permitted_write(path) for path in args[:2]):
                raise PermissionError("R18_REPLAY_BLOCKED_MUTATION: " + event)
        elif event in ("os.system", "os.exec", "os.posix_spawn", "os.spawn"):
            raise PermissionError("R18_REPLAY_BLOCKED_PROCESS: " + event)

    os.chdir(script.parent)
    sys.path.insert(0, str(script.parent))
    sys.path.insert(1, str(ROOT / "tests"))
    builtins.open = guarded_open
    io.open = guarded_io_open
    Path.exists = guarded_exists
    Path.stat = guarded_stat
    importlib.util.spec_from_file_location = guarded_spec
    sys.dont_write_bytecode = True
    sys.argv = [str(script), *arguments]
    print(json.dumps({"r18_replay_script": str(script.relative_to(ROOT)),
                      "script_sha256": hashlib.sha256(script.read_bytes()).hexdigest(),
                      "scratch_directory": str(scratch),
                      "isolated_temporary_directory": str(temporary),
                      "isolated_results_directory": str(results),
                      "arguments": arguments, "private_git_controls": controls,
                      "scope": "Read-only published diagnostic; exit code is not a semantic acceptance verdict."}), flush=True)
    sys.addaudithook(audit)
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as exc:
        return int(exc.code or 0) if isinstance(exc.code, (int, type(None))) else 1
    except BaseException:
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
