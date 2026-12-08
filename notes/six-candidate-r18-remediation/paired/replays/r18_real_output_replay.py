"""R18 assessment V1/V2: replay the recorded real model responses through this tree's candidates.

Usage (inside a paired tree): r18_real_output_replay.py MODE RUN SLOTS OUT_DIR
  MODE   trace       -> notes/submissions/.../real-inference-repro/replay_trace.py (S0/M0 validator trace; V1)
         exceptions  -> replay_exceptions.py (distinct exceptions inside the artifact; V2)
  RUN    run1 | run2 | run3 of notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro
  SLOTS  comma-separated slots whose recorded episodes are replayed (e.g. S0,M0 or S1,M1,X0,X1)
  OUT_DIR the job's private scratch (created; exclusive)

No paid calls and no network: the recorded response bodies are returned in order by the
reviewers' ReplayProxy. As `live_compile_repro.py --dry` stages a run directory, OUT_DIR gets
the recorded calls.jsonl and, for each slot, `<slot>-tree.py` = this tree's miners/ artifact
(the side's candidate). The reviewers' scripts are this tree's adapted copies (their absolute
private-root literals routed to the tree) and run unmodified via runpy; their JSON reports are
written into OUT_DIR. Episodes are traced by the paired tracer like any other replay.
"""
from pathlib import Path
import runpy
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
REPRO = ROOT / "notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro"
ARTIFACTS = {"S0": "miners/01_single_precision/agent.py", "S1": "miners/01_single_precision/agent_v1.py",
             "M0": "miners/02_multi_optimizer/agent.py", "M1": "miners/02_multi_optimizer/agent_v1.py",
             "X0": "miners/03_mixed_adaptive/agent.py", "X1": "miners/03_mixed_adaptive/agent_v1.py"}
SCRIPTS = {"trace": "replay_trace.py", "exceptions": "replay_exceptions.py"}


def main():
    mode, run, slots, out = sys.argv[1], sys.argv[2], sys.argv[3].split(","), Path(sys.argv[4])
    assert mode in SCRIPTS and run in ("run1", "run2", "run3") and all(slot in ARTIFACTS for slot in slots)
    out.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(REPRO / run / "calls.jsonl", out / "calls.jsonl")
    for slot in slots:
        shutil.copyfile(ROOT / ARTIFACTS[slot], out / f"{slot}-tree.py")
    script = REPRO / SCRIPTS[mode]
    sys.path.insert(0, str(script.parent))
    saved = list(sys.argv)
    # replay_trace replays every episode of the run (its staged slots must cover them); replay_exceptions takes slot filters.
    sys.argv = [str(script), str(out)] + (slots if mode == "exceptions" else [])
    try:
        runpy.run_path(str(script), run_name="__main__")
    finally:
        sys.argv = saved


if __name__ == "__main__":
    main()
