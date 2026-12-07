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
spec = importlib.util.spec_from_file_location("r15_historical_child_snapshot", os.environ["PAIRED_HISTORICAL_CHILD"])
child = importlib.util.module_from_spec(spec)
spec.loader.exec_module(child)
child.ROOT = TREE
# R16: the archive root is per invocation (review-evidence or the zero-score analysis root).
child.ARCHIVE = Path(os.environ.get("PAIRED_HISTORICAL_ARCHIVE", str(TREE / "notes/review-evidence"))).resolve()
assert child.ARCHIVE.is_relative_to(TREE), "archive root must lie inside this tree"
tracer.install(os.environ["PAIRED_TRACE_ROOTS"].split(os.pathsep), str(TREE))
REAL_WINNERS = os.path.realpath(TREE / "winners")
# Use the snapshot child's own winner-source label so outcome() classifies it as a blocked effect.
WINNER_LABEL = next(label for label in ("R16_REPLAY_BLOCKED_WINNER_SOURCE", "R15_REPLAY_BLOCKED_WINNER_SOURCE")
                    if label in Path(os.environ["PAIRED_HISTORICAL_CHILD"]).read_text())
_EMITTED = []


def emit(status, code=None):
    if _EMITTED:
        return
    _EMITTED.append(status)
    episodes = tracer.drain()
    json.dump({"status": status, "returncode": code, "episodes": episodes, "late_calls": tracer.take_late(),
               "instrumented_methods": sorted(set(tracer.INSTRUMENTED))}, OUT, sort_keys=True, ensure_ascii=False)
    OUT.write("\n")
    OUT.flush()


def on_term(signum, frame):
    emit("partial_timeout", 124)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(124)


def real_winner_guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.path.realpath(os.fsdecode(args[0]))
        if path.endswith(".py") and (path + os.sep).startswith(REAL_WINNERS + os.sep):
            raise PermissionError(WINNER_LABEL)


signal.signal(signal.SIGTERM, on_term)
sys.addaudithook(real_winner_guard)
code = 1
try:
    code = child.main()
finally:
    emit("complete", code)
raise SystemExit(code)
