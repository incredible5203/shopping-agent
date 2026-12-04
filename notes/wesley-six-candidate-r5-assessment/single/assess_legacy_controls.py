"""Exact prior-style need and q04 controls, offline and read-only.

Past SINGLE sources are loaded from authenticated Git blobs into temporary
files. They are our prior implementations, not archived winner agents.
"""
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PUBLISHED = ROOT / "notes/review-evidence/wesley-probes/round11-bc55fe9/single"
sys.path.insert(0, str(PUBLISHED))
import base7 as B
import e2e_src as E

records = []


def record(label, candidate, module, world, contract, **hooks):
    result = B.run(module, world, contract, **hooks)
    records.append({"label": label, "candidate": candidate,
                    **{k: v for k, v in result.items() if not k.startswith("_")},
                    "withdrawals": sum(m.startswith("Do you withdraw") for m in world.messages),
                    "actions": world.calls})


for explained in (False, True):
    need = "Yes, it really has to be Wi-Fi 6." + (" The old one kept dropping out." if explained else "")
    for withdrawal in ("Yes.", "No, there's nothing else."):
        for candidate, module in B.AGENTS.items():
            def shopper(message, world):
                if message.startswith("Do you withdraw"):
                    return withdrawal
                if "observed property" in message:
                    return need if "wifi" in message.casefold() else "No preference."
                return "Yes."
            def reply(ctx):
                text, q = ctx["reply"], ctx["question"]
                if q.get("propositions") == ["observed_property"]:
                    return {"answers": [], "changes": [{"target": "new:1:wifi_standard", "action": "add", "field": "wifi_standard", "op": "eq", "value": "Wi-Fi 6", "unit": "", "hard": True, "quote": "it really has to be Wi-Fi 6"}],
                            "conditions": [], "no_preference": False, "conditions_accounted": True}
                answer = bool(re.match(r"\s*yes\b", text, re.I))
                return {"answers": [{"id": q["id"], "answer": answer, "quote": text}], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True}
            w = B.World(E.catalog(), E.BASE, max_steps=38, shopper=shopper)
            record(f"prior-need explained={explained} withdrawal={withdrawal!r}", candidate, module, w,
                   E.compiled(E.BASE, cheapest=False, global_scope=True), observe_hook=E.observe,
                   relation_hook=E.relation, reply_hook=reply)

QN = "Buy one widget under 100 credits, anything but red. Ask me for approval before you buy."


def fact_shopper(message, world):
    if "crimson" in message:
        return "No, crimson is basically red." if "anything but red" not in message else "No, crimson is red, so it does not meet that."
    if "navy" in message:
        return "Yes." if "anything but red" in message else "No, navy is not red."
    return "Yes."


def relation(ctx):
    raw = ctx["listing"]["raw"]
    return {"relations": [{"item": "1", "id": raw["id"], "sku": ctx["listing"]["sku"], "member": True,
                           "preserved_qualifiers": True, "contradictions": [],
                           "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [], "bindings": []}]}


historical = {}
with tempfile.TemporaryDirectory(prefix="oro-r5-single-v6-") as temporary:
    agents = dict(B.AGENTS)
    for candidate, source in (("S0", "implementations/single_precision/agent.py"), ("S1", "implementations/single_precision/alternate.py")):
        blob = subprocess.check_output(["git", "show", f"06c1461:{source}"], cwd=ROOT)
        path = Path(temporary) / f"{candidate}.py"
        path.write_bytes(blob)
        name = f"r5_single_v6_{candidate}"
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        agents[candidate+"-previous"] = module
        historical[candidate] = {"git_object": f"06c1461:{source}", "sha256": hashlib.sha256(blob).hexdigest(), "bytes": len(blob), "identity": module.IMPLEMENTATION_ID}
    for quote in ("red", "anything but red"):
        for candidate, module in agents.items():
            w = B.World([B.product("w1", "Crimson widget", 40, color="crimson"), B.product("w2", "Navy widget", 45, color="navy")], QN, shopper=fact_shopper)
            c = B.contract(w, kind="widget", quote="widget", query="widget", approval="Ask me for approval before you buy",
                           constraints=[{"id": "c-red", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": quote, "exact": False}])
            c["items"][0]["requirement"] = {"not": {"atom": "c-red"}}
            record("q04 exact prior-style quote="+quote, candidate, module, w, c, relation_hook=relation)

payload = {"historical_identities": historical, "records": records}
(HERE / "legacy-controls.json").write_text(json.dumps(payload, indent=2)+"\n")
for r in records:
    print(r["label"], r["candidate"], r["outcome"], "questions", r["questions"], "withdrawals", r["withdrawals"])
print("Actual-entrypoint episodes:", len(records))
