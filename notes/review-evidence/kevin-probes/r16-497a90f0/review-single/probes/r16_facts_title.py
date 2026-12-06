"""r11 S0 s3 F2 lost completion: condition model bound to @title; parent facts.model observed. Honest shoppers instead of always-Yes."""
import sys, copy, json
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
import lib16
from lib16 import A, MP
from harness import World, ScriptedModel, tf6_contract, run
class FactsModel(ScriptedModel):
    def output(self, payload, context):
        if "question" in context and "reply" in context:
            reply = context["reply"]; q = context["question"]
            if q.get("propositions") == ["observed_property"] and "BL22B" in reply:
                return {"answers": [], "changes": [{"target": "new:1:" + q["field"], "action": "replace", "field": q["field"], "op": "eq", "value": "BL22B", "unit": "", "hard": True, "quote": "BL22B"}],
                        "conditions": [], "no_preference": False, "conditions_accounted": True,
                        "source_clauses": [{"quote": reply.rstrip("."), "kind": "change", "targets": ["new:1:" + q["field"]]}]}
            if "No preference" in reply:
                return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True,
                        "source_clauses": [{"quote": reply.rstrip("."), "kind": "no_preference", "owner": {"question_id": q["id"], "role": "response"},
                                            "speech": {"question_id": q["id"], "role": "indifference", "referent": "asked_field", "value": None, "residual": []}}]}
        out = super().output(payload, context)
        if "observation" in context and isinstance(context["observation"], dict) and "variants" in context["observation"]:
            out["records"][0]["attributes_path"] = ["facts"]
        if "listing" in context:
            raw = context["listing"]["raw"]
            for rel in out["relations"]:
                rel["values"] = [v for v in rel["values"] if v["condition"] != "model"] + [
                    {"condition": "model", "actual": raw["facts"]["model"], "expected": "BL22B", "relation": "equal" if raw["facts"]["model"] == "BL22B" else "different", "path": ["facts", "model"], "quote": raw["facts"]["model"]}]
        return out
def contract(field):
    c = tf6_contract(None); c["fallbacks"] = []
    c["items"][0]["constraints"] = [{"id": "model", "field": field, "op": "eq", "value": "BL22B", "unit": "", "hard": True, "quote": "BL22B"}]
    return c
print(lib16.ident())
for label, shop in [("always-Yes", lambda m: "Yes."), ("honest value", lambda m: "It has to be the BL22B." if "observed property model" in m or "What model" in m else "Yes."),
                    ("honest no-pref", lambda m: "No preference." if "observed property model" in m else "Yes.")]:
    for s in lib16.SLOTS + ("S0sub",):
        w = World(); w.shopper = shop
        with MP():
            r = run(w, FactsModel(w, contract("@title")), A[s])
        print(f"{label:15} {s:7} {r.outcome:30} steps={r.steps:2} msgs={len(w.messages)} blocked={sorted(set(b for b in r.blocked if b))}")
        for m in w.messages: print("        msg:", m[:140])
