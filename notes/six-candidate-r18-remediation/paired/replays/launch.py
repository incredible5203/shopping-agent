"""Run one adapted replay case inside a materialized paired tree (R16 copy; adds {tmp}/{root} argv placeholders).

Usage: python paired_replays/launch.py CASE_ID OUTPUT_JSON
The tracer is installed before any harness/candidate import. Episodes are
grouped by explicit driver marks (adapted drivers) or kept in execution order
(unmodified reviewer scripts run through runpy). Nothing is written except the
exclusive OUTPUT_JSON; stdout/stderr are captured by the paired runner.
"""
import json
import os
from pathlib import Path
import runpy
import sys
import traceback

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
assert Path(os.environ["ORO_PAIRED_ROOT"]).resolve() == ROOT, "ORO_PAIRED_ROOT must name this tree"
sys.path.insert(0, str(HERE))
import paired_tracer as tracer
from cases import CASES

tracer.install([str(ROOT / "tests"), str(ROOT / "notes/review-evidence"),
                str(ROOT / "notes/wesley-six-candidate-r4-assessment"), str(ROOT / "notes/submissions"), str(HERE)], str(ROOT))


def main():
    case_id, output = sys.argv[1], Path(sys.argv[2])
    spec = CASES[case_id]
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        os.environ.pop(key, None)
    os.environ.update(spec.get("env", {}))
    os.environ.setdefault("ORO_PRIVATE_ROOT", str(ROOT))
    script = (ROOT / spec["script"]).resolve()
    error = None
    saved = list(sys.argv)
    # {tmp}: this job's private scratch (exclusive outputs); {root}: this tree.
    argv = [value.replace("{tmp}", os.environ["TMPDIR"]).replace("{root}", str(ROOT)) for value in spec.get("argv", [])]
    sys.argv = [str(script), *argv]
    sys.path.insert(0, str(script.parent))
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as stop:
        if stop.code not in (0, None):
            error = {"type": "SystemExit", "message": str(stop.code)}
    except BaseException as caught:
        error = {"type": type(caught).__name__, "message": str(caught)[:400],
                 "traceback_tail": traceback.format_exc().splitlines()[-6:]}
    finally:
        sys.argv = saved
    tail = tracer.drain()
    cases = list(tracer.CASES)
    if tail or not cases:
        # Always emit one record so a case without episodes is still paired.
        cases.append({"label": "<unmarked>", "episodes": tail})
    with output.open("x", encoding="utf-8") as handle:
        json.dump({"case": case_id, "spec": spec, "error": error, "cases": cases, "late_calls": tracer.take_late(),
                   "instrumented_methods": sorted(set(tracer.INSTRUMENTED))}, handle, sort_keys=True, ensure_ascii=False)
        handle.write("\n")


if __name__ == "__main__":
    main()
