"""Run inspected R14 SINGLE probes with immutable Git comparison loading.

No restore script, rerun-all script or archived winner is executed. Historical
sources are read from Git into a fresh temporary namespace, never probe paths.
Only this new assessment directory receives records; stdout/stderr are external
redirects belonging to that same directory.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
import types

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PROBES = ROOT / "notes/review-evidence/kevin-probes/r14-5963aa9/review-single/probes"
ALLOWED = {"r14_wording", "r14_multiunit", "r14_money", "r14_money_v15", "r14_approval", "r14_trigger", "r14_tf6_sweep", "r14_checkout_published"}
name = sys.argv[1]
assert name in ALLOWED
sys.path.insert(0, str(PROBES))
sys.path.insert(0, str(ROOT / "notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes"))
import lib13
import lib


def load(path, module_name):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def source_hashes():
    paths = [ROOT / "implementations/single_precision" / n for n in ("agent.py", "alternate.py")]
    paths += [ROOT / "miners/01_single_precision" / n for n in ("agent.py", "agent_v1.py")]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


original_load = lib.load
before = source_hashes()
started = time.monotonic()
historical = {}
with tempfile.TemporaryDirectory(prefix="oro-r14-single-git-") as temporary:
    def historical_module(commit, filename, module_name):
        raw = subprocess.check_output(["git", "show", commit+":implementations/single_precision/"+filename], cwd=ROOT)
        path = Path(temporary) / (commit+"_"+module_name+".py")
        path.write_bytes(raw)
        historical[commit+":"+filename] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
        return load(path, module_name)

    fake = types.ModuleType("r14lib")
    fake.A = dict(lib13.A)
    fake.A.update(S0old=historical_module("11fa34d", "agent.py", "r14_control_s0_v16"),
                  S1old=historical_module("11fa34d", "alternate.py", "r14_control_s1_v14"))
    fake.MP, fake.SLOTS = lib13.MP, ("S0old", "S0", "S1old", "S1")
    fake.OLD = "<immutable-git>/"
    sys.modules["r14lib"] = fake

    def safe_load(path, module_name):
        if str(path).startswith(fake.OLD):
            basename = Path(path).name
            commit = "4ff492d" if basename in {"S0_v15.py", "S1_v13.py"} else "11fa34d"
            filename = "agent.py" if basename.startswith("S0") else "alternate.py"
            return historical_module(commit, filename, module_name)
        return original_load(path, module_name)

    lib.load = safe_load
    def safe_previous():
        return {"S0p": historical_module("4ff492d", "agent.py", "r14_prior_s0"),
                "S1p": historical_module("4ff492d", "alternate.py", "r14_prior_s1")}
    lib13.load_prev = safe_previous
    try:
        runpy.run_path(str(PROBES / (name+".py")), run_name="__main__")
    finally:
        after = source_hashes()
        record = {"probe": str((PROBES/(name+".py")).relative_to(ROOT)),
            "probe_sha256": hashlib.sha256((PROBES/(name+".py")).read_bytes()).hexdigest(),
            "command": "PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=1 python notes/six-candidate-r14-assessment/single/run_probe.py "+name,
            "duration_seconds": time.monotonic()-started, "source_artifact_before": before,
            "source_artifact_after": after, "stable": before == after, "historical_git_objects": historical,
            "adapter_change": "Only r14lib historical file loading and lib13.load_prev use immutable Git/temp objects. Probe source, world facts and scripted responses remain unchanged."}
        with (OUT/(name+".command.json")).open("x") as handle:
            json.dump(record, handle, indent=2); handle.write("\n")
        assert before == after
