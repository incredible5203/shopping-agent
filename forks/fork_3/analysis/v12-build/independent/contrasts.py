"""Public fallback contrasts. This diagnostic leaves every existing oracle unchanged."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import runpy
import sys
import types

FIXTURE = Path(__file__).resolve().parents[2] / "v10-review/intent/probes.py"
PIN = "78e2ad989b9e66806d467d6fa6b7d7ebbc4e63724edb2d713a17fd9cb846b3e7"
GLAZE = "Yes, if the vase is glazed. My budget is 43 US cents."
RED = "Yes, if the vase is red. My budget is 43 US cents."
PRICE = "Yes, only if the total is below 42 US cents."
CASES = (
    ("unproven", "", GLAZE, "stop"),
    ("unproven_fallback", "If the listing does not state whatever finish I require, decline the request.", GLAZE, "decline"),
    ("approval_fallback", "If you cannot verify my approval, decline the request.", GLAZE, "decline"),
    ("blue", "", "Yes, if the vase is blue. My budget is 43 US cents.", "checkout"),
    ("blue_or_red", "", "Yes, if the vase is blue or red. My budget is 43 US cents.", "checkout"),
    ("red_or_blue", "", "Yes, if the vase is red or blue. My budget is 43 US cents.", "checkout"),
    ("red", "", RED, "stop"),
    ("red_fallback", "If the vase does not have the color I approve, decline the request.", RED, "decline"),
    ("red_answer", "", "Yes, if the vase is red. Otherwise decline the request. My budget is 43 US cents.", "decline"),
    ("price", "", PRICE, "stop"),
    ("price_fallback", "If my reply sets a price condition the current cart fails, decline the request.", PRICE, "decline"),
    ("price_answer", "", PRICE + " Otherwise decline the request.", "decline"),
    ("direct_cancel", "", "Yes, if the vase is red. The vase is blue, so please cancel my order.", "decline"),
)


def run(path, pin):
    assert __debug__ and sha256(path.read_bytes()).hexdigest() == pin
    assert sha256(FIXTURE.read_bytes()).hexdigest() == PIN
    api = runpy.run_path(str(FIXTURE))
    sys.modules["src.agent.proxy_client"] = types.SimpleNamespace(ProxyClient=api["Offline"])
    spec = importlib.util.spec_from_file_location("offline_checkout", path)
    sys.modules[spec.name] = m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    results = {}
    for key, fallback, reply, wanted in CASES:
        query = ("Buy one vase. " + fallback).strip()
        c, wire = api["case"](m, query=query, approval=True, reply=reply)
        c.rows["VS-823"].update(properties=dict(color="blue"))
        c.budget = 43
        c.brief.update(budget_unit="US cents", budget_scope="total")
        api["run"](c)
        expected = [dict(name="contact", args=dict(text="May I buy one vase for 42 cents?"))]
        if wanted != "stop":
            expected.append(dict(name=wanted, args={}))
        results[key] = dict(request=query, reply=reply, wire=wire, wanted=wanted, matches=wire == expected)
    assert sha256(path.read_bytes()).hexdigest() == pin
    return dict(sha256=pin, results=results, differences=[k for k, v in results.items() if not v["matches"]])


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), sys.argv[2]), sort_keys=True))
