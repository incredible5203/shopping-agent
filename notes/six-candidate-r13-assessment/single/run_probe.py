"""Run an inspected Kevin R13 probe without its historical-file write helper.

This assessment-only runner changes no miner, original probe or old evidence.
It loads the two 4ff492d comparison sources from immutable Git objects in memory.
Every environment/model interaction remains the probe's scripted offline fixture.
"""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import time
import types

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PROBES = ROOT / "notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes"
ALLOWED = {
    "t_money_cause", "t_money_fresh", "t_failed_observe_trace", "t_multiunit",
    "t_wording_fresh", "t_tf6_trigger", "t_tf6_trigger_paraphrase",
    "t_approval_money", "t_approval_money_sc", "t_rank", "t_range_bounds",
    "t_framing", "t_property_units", "t_prompts", "t_static",
}
name = sys.argv[1]
if name not in ALLOWED:
    raise SystemExit("Probe was not inspected/authorized by this runner")
sys.path.insert(0, str(PROBES))
import lib13


def previous_in_memory():
    result = {}
    for slot, filename, expected in (
        ("S0p", "agent.py", "8e612a51408aa9ab3ba432ed4fce995edd4fb4163cde18e7083779f09f222ef7"),
        ("S1p", "alternate.py", "b478e004f85a065f8191f1c3eb27ba3dc912503420d34aa36a869bb4e2c044f2"),
    ):
        raw = subprocess.check_output(
            ["git", "show", "4ff492d:implementations/single_precision/" + filename], cwd=ROOT
        )
        assert hashlib.sha256(raw).hexdigest() == expected
        module = types.ModuleType("r13_assessment_previous_" + slot)
        module.__file__ = "<git:4ff492d:implementations/single_precision/" + filename + ">"
        sys.modules[module.__name__] = module
        exec(compile(raw, module.__file__, "exec"), module.__dict__)
        result[slot] = module
    return result


lib13.load_prev = previous_in_memory
targets = [
    ROOT / "implementations/single_precision/agent.py",
    ROOT / "implementations/single_precision/alternate.py",
    ROOT / "miners/01_single_precision/agent.py",
    ROOT / "miners/01_single_precision/agent_v1.py",
]
def hashes():
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in targets}

before = hashes()
start = time.monotonic()
try:
    runpy.run_path(str(PROBES / (name + ".py")), run_name="__main__")
finally:
    after = hashes()
    record = {
        "probe": str((PROBES / (name + ".py")).relative_to(ROOT)),
        "probe_sha256": hashlib.sha256((PROBES / (name + ".py")).read_bytes()).hexdigest(),
        "command": "PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python notes/six-candidate-r13-assessment/single/run_probe.py " + name,
        "duration_seconds": time.monotonic() - start,
        "before": before, "after": after, "stable": before == after,
        "modification": "Only lib13.load_prev was replaced with immutable Git-object loading in memory; no original probe bytes or scripted responses changed.",
    }
    path = OUT / (name + ".command.json")
    if path.exists():
        raise RuntimeError("Refusing to overwrite an existing assessment command record")
    path.write_text(json.dumps(record, indent=2) + "\n")
