"""Selected inspected prior probes; safe immutable-Git loader, no restoration."""
import hashlib
import importlib.util
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
R12 = ROOT / "notes/review-evidence/kevin-probes/r12-4ff492d/review-single/probes"
R13 = ROOT / "notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes"
ALLOWED = {"p_money": R12, "p_wording": R12, "t_money_fresh": R13,
           "t_multiunit": R13, "t_tf6_trigger_paraphrase": R13}
name = sys.argv[1]
assert name in ALLOWED
sys.path.insert(0, str(R13))
import lib13
import lib

historical = {}
paths = ["implementations/single_precision/agent.py", "implementations/single_precision/alternate.py",
         "miners/01_single_precision/agent.py", "miners/01_single_precision/agent_v1.py"]
hashes = lambda: {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in paths}
before = hashes()
with tempfile.TemporaryDirectory(prefix="oro-r14-single-prior-") as temporary:
    def previous(commit, slot):
        filename = "agent.py" if slot == "S0" else "alternate.py"
        raw = subprocess.check_output(["git", "show", commit + ":implementations/single_precision/" + filename], cwd=ROOT)
        path = Path(temporary) / (commit + slot + ".py")
        path.write_bytes(raw)
        key = "r14_prior_" + commit + slot
        spec = importlib.util.spec_from_file_location(key, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[key] = module
        spec.loader.exec_module(module)
        historical[commit + ":" + filename] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
        return module
    current = dict(lib13.A)
    def safe_agents(old=False):
        result = dict(current)
        if old:
            result.update(S0old=previous("7a65782", "S0"), S1old=previous("7a65782", "S1"))
        return result
    lib.agents = safe_agents
    lib13.load_prev = lambda: {"S0p": previous("4ff492d", "S0"), "S1p": previous("4ff492d", "S1")}
    path = ALLOWED[name] / (name + ".py")
    try:
        runpy.run_path(str(path), run_name="__main__")
    finally:
        after = hashes()
        record = {"probe": str(path.relative_to(ROOT)), "probe_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                  "command": "PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=1 python notes/six-candidate-r14-assessment/single/prior_focus.py " + name,
                  "historical": historical, "source_artifact_before": before, "source_artifact_after": after,
                  "stable": before == after, "adapter": "Only prior-agent loading is replaced by immutable Git objects in a temporary namespace."}
        with (OUT / ("prior-" + name + ".command.json")).open("x") as handle:
            json.dump(record, handle, indent=2)
            handle.write("\n")
        assert before == after
