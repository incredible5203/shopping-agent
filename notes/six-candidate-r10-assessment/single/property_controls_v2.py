"""Read-only native controls for the round-10 SINGLE property claims.

Original probes and miners are imported unchanged. New cases vary only the
scripted interpretation's source-role detail and the actual shopper's scoped
withdrawal/approval wording. Every action is chosen by the native controller.
"""
import contextlib
import copy
import hashlib
import importlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROBES = ROOT / "notes/review-evidence/wesley-probes/round16-9130718/single"
sys.path.insert(0, str(PROBES))
with (HERE / "property-control-import-v2.stdout").open("w") as stdout, (HERE / "property-control-import-v2.stderr").open("w") as stderr:
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        P = importlib.import_module("r16_s3_heldout_property")
import base7 as B


def run_case(which, *, reason=True, approval="Yes.", withdrawal="Yes.", metadata="legacy"):
    style = dict(P.STYLES["heldout"])
    if not reason:
        style["need"] = "Wi-Fi 6."
    style["approve"], style["withdraw"] = approval, withdrawal
    name = "heldout"
    P.STYLES[name] = style
    interpretations = []
    original_reply = P.reply_factory(name)
    def reply(context):
        value = original_reply(context)
        text, question = context["reply"], context["question"]
        if metadata == "source" and text == style["need"]:
            target = "new:1:wifi_standard"
            value["source_clauses"] = [{"quote": "Wi-Fi 6", "kind": "change", "owner": {"question_id": question["id"], "role": "change", "target": target}}]
            if reason:
                value["source_clauses"].append({"quote": "as we work from home", "kind": "neutral", "owner": {"question_id": question["id"], "role": "explanation", "target": target}})
        if metadata == "source" and text == style["approve"] and "approval" in question.get("propositions", []):
            value["source_clauses"] = [{"quote": text.rstrip("."), "kind": "answer", "targets": [question["id"]], "owner": {"question_id": question["id"], "role": "response"}, "speech": {"question_id": question["id"], "role": "decision", "value": True, "referent": "proposal", "residual": []}}]
        interpretations.append({"context": context, "interpretation": copy.deepcopy(value)})
        return value
    agent = B.AGENTS[which]
    original = agent.VerificationFSM if which == "S0" else agent.PrecisionProofs
    states = []
    class Capture(original):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            states.append(self)
    class_name = "VerificationFSM" if which == "S0" else "PrecisionProofs"
    setattr(agent, class_name, Capture)
    try:
        world = B.World(P.E.catalog(), P.E.BASE, max_steps=38, shopper=P.shopper_factory(name))
        result = B.run(agent, world, P.E.compiled(P.E.BASE, cheapest=False, global_scope=False), observe_hook=P.E.observe, relation_hook=P.E.relation, reply_hook=reply)
    finally:
        setattr(agent, class_name, original)
    state = states[-1]
    result = {key: value for key, value in result.items() if not key.startswith("_")}
    final = {key: copy.deepcopy(getattr(state, key)) for key in ("pending", "items", "answers", "rules", "question_history", "procedure_done", "duties", "recovery_attempts") if hasattr(state, key)}
    result.update(candidate=which, source_sha256=hashlib.sha256(Path(agent.__file__).read_bytes()).hexdigest(), reason=reason, approval=approval, withdrawal=withdrawal, metadata=metadata, interpretations=interpretations, final_state=final)
    return result


rows = []
cases = [
    {"reason": True, "approval": "Sure, you're good to go.", "withdrawal": "Yes, withdraw it — that was just context.", "metadata": "legacy"},
    {"reason": True, "approval": "Yes.", "withdrawal": "Yes, withdraw it — that was just context.", "metadata": "legacy"},
    {"reason": True, "approval": "Yes.", "withdrawal": "Yes.", "metadata": "legacy"},
    {"reason": False, "approval": "Sure, you're good to go.", "withdrawal": "Yes.", "metadata": "legacy"},
    {"reason": False, "approval": "Sure, you're good to go.", "withdrawal": "Yes.", "metadata": "source"},
    {"reason": False, "approval": "Yes.", "withdrawal": "Yes.", "metadata": "legacy"},
    {"reason": True, "approval": "Yes.", "withdrawal": "Yes.", "metadata": "source"},
    {"reason": True, "approval": "Yes.", "withdrawal": "Yes, withdraw it — that was just context.", "metadata": "source"},
]
for index, case in enumerate(cases):
    for candidate in ("S0", "S1"):
        record = run_case(candidate, **case)
        record["case"] = index
        rows.append(record)
        print(json.dumps({key: record[key] for key in ("case", "candidate", "outcome", "questions", "messages", "blocked", "episode", "exception")}, ensure_ascii=False))
output = HERE / "property-controls-v2.json"
assert not output.exists(), output
output.write_text(json.dumps({"scope": "Plain source-shaped world only; source-role detail and fresh actual answer controls. No model accuracy or race scores.", "rows": rows}, indent=2, default=str)+"\n")
