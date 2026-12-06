"""Capture the corrected R14 product-bearing money fixture's actual authority."""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes"))
import lib13

agents = dict(lib13.A)
data = {"cases": [], "historical": {}, "command": "PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=1 python notes/six-candidate-r14-assessment/single/product_controls.py"}
paths = ["implementations/single_precision/agent.py", "implementations/single_precision/alternate.py", "miners/01_single_precision/agent.py", "miners/01_single_precision/agent_v1.py"]
hashes = lambda: {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
data["source_artifact_before"] = hashes()
with tempfile.TemporaryDirectory(prefix="oro-r14-single-product-") as temporary:
    for slot, filename in (("S0v15", "agent.py"), ("S1v13", "alternate.py")):
        raw = subprocess.check_output(["git", "show", "4ff492d:implementations/single_precision/" + filename], cwd=ROOT)
        path = Path(temporary)/(slot+".py")
        path.write_bytes(raw)
        spec = importlib.util.spec_from_file_location("r14_product_"+slot, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        agents[slot] = module
        data["historical"][slot] = {"git_object": "4ff492d:implementations/single_precision/"+filename, "sha256": hashlib.sha256(raw).hexdigest()}
    adapter = types.ModuleType("r14lib")
    adapter.A, adapter.MP = agents, lib13.MP
    sys.modules["r14lib"] = adapter
    source = ROOT / "notes/review-evidence/kevin-probes/r14-5963aa9/review-single/probes/r14_money.py"
    tree = ast.parse(source.read_text())
    body = []
    for node in tree.body:
        if isinstance(node, ast.For):
            break
        body.append(node)
    money = types.ModuleType("r14_product_money")
    exec(compile(ast.Module(body=body, type_ignores=[]), str(source), "exec"), money.__dict__)
    for slot in ("S0v15", "S0", "S1v13", "S1"):
        for answer in ("At most 100 credits.", "At most 90 credits."):
            with lib13.MP() as mp:
                world, client, events = money.pb_case(agents[slot], mp, "Want a red widget around 100 credits, in stock", answer, 100)
            record = {"slot": slot, "answer": answer, "query": world.query, "products": copy.deepcopy(world.products), "calls": copy.deepcopy(world.calls), "purchases": copy.deepcopy(world.purchases), "events": copy.deepcopy(events), "model_requests": copy.deepcopy(client.requests)}
            data["cases"].append(record)
            print(slot, repr(answer), "purchases", world.purchases, "calls", len(world.calls), "questions", [c["args"].get("message") for c in world.calls if c["name"] == "AskShopper"])
data["source_artifact_after"] = hashes()
data["stable"] = data["source_artifact_before"] == data["source_artifact_after"]
data["probe_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
data["fixture_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
with (OUT/"product-controls.json").open("x") as handle:
    json.dump(data, handle, indent=2)
    handle.write("\n")
assert data["stable"]
