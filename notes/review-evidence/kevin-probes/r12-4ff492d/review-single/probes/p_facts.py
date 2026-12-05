"""Product-level facts vs variant listings (S0-K1/S1 analogue), public TF6 view shape {facts, variants[options]}.

The hard condition model==BL22B; the observe adapter binds attributes_path to the real product `facts` key.
Field naming variants: '@product.model' (new namespace; never mentioned in the request prompt), 'model', 'facts.model'.
Catalog casing: 'BL22B' (team fixtures) and 'bl22b' (the actual recorded TF6 view).
"""
import sys, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/S0")
import lib
from harness import World, ScriptedModel, tf6_contract, run
A = lib.agents()

class FactsModel(ScriptedModel):
    def __init__(self, *a, attr_key="facts", **k):
        super().__init__(*a, **k); self.attr_key = attr_key
    def output(self, payload, context):
        out = super().output(payload, context)
        o = context.get("observation")
        if "observation" in context and isinstance(o, dict) and "variants" in o:
            out["records"][0]["attributes_path"] = [self.attr_key]
        if "listing" in context:
            raw = context["listing"]["raw"]; model = raw.get(self.attr_key, {}).get("model", "")
            for rel in out["relations"]:
                rel["values"] = [v for v in rel["values"] if v["condition"] != "model"] + [
                    {"condition": "model", "actual": model, "expected": "BL22B", "relation": "equal" if model.upper() == "BL22B" else "different",
                     "path": [self.attr_key, "model"], "quote": model}]
        return out

def contract(field):
    c = tf6_contract(None); c["fallbacks"] = []
    c["items"][0]["constraints"] = [{"id": "model", "field": field, "op": "eq", "value": "BL22B", "unit": "", "hard": True, "exact": True, "quote": "BL22B"}]
    return c

def world(case="BL22B", key="facts", variant_model=None):
    w = World()
    for p in w.products:
        m = p.pop("facts")["model"]
        p[key] = {"model": m if case == "BL22B" else m.lower(), "condition": "new"}
        if variant_model is not None:
            for v in p["variants"]: v["model"] = variant_model
    return w

for slot in ("S0", "S1"):
    print("=====", slot)
    for field in ("@product.model", "model", "facts.model"):
        for case in ("BL22B", "bl22b"):
            with lib.MP():
                w = world(case); r = run(w, FactsModel(w, contract(field)), A[slot])
            print(f"  field={field!r:17} catalog={case}: {r.outcome:30} steps={r.steps} msgs={len(w.messages)} calls={r.calls}")
    # attributes under a different product key, e.g. 'specs'
    with lib.MP():
        w = world("BL22B", key="specs"); r = run(w, FactsModel(w, contract("@product.model"), attr_key="specs"), A[slot])
    print(f"  field='@product.model' key=specs : {r.outcome:30} steps={r.steps}")
    # conflicting variant-local model
    with lib.MP():
        w = world("BL22B", variant_model="OTHER"); r = run(w, FactsModel(w, contract("@product.model")), A[slot])
    print(f"  field='@product.model' variant.model=OTHER (conflict; expect no buy): {r.outcome}")
