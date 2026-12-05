"""Parent-level `facts` are invisible to variant listings; global objectives need impossible coverage."""
import copy
from harness import World, ScriptedModel, tf6_contract, run, TF6


def show(label, r, w):
    print(f"[{label}] outcome={r.outcome} env_steps={r.steps} inference_calls={r.inference}")
    print("    calls:", r.calls)
    if w.messages:
        print("    messages:", w.messages)
    print("    blocked:", sorted(set(b for b in r.blocked if b)))


class FactsModel(ScriptedModel):
    """Same as the team's adapter, but binds attributes_path to the real `facts` key."""
    def output(self, payload, context):
        out = super().output(payload, context)
        if "observation" in context and isinstance(context["observation"], dict) and "variants" in context["observation"]:
            out["records"][0]["attributes_path"] = ["facts"]
        if "listing" in context:
            raw = context["listing"]["raw"]
            for rel in out["relations"]:
                rel["values"] = [v for v in rel["values"] if v["condition"] != "model"] + [
                    {"condition": "model", "actual": raw["facts"]["model"], "expected": "BL22B", "relation": "equal" if raw["facts"]["model"] == "BL22B" else "different",
                     "path": ["facts", "model"], "quote": raw["facts"]["model"]}]
        return out


def hard_fact_contract(field):
    c = tf6_contract(None)
    c["fallbacks"] = []
    c["items"][0]["constraints"] = [{"id": "model", "field": field, "op": "eq", "value": "BL22B", "unit": "", "hard": True, "quote": "BL22B"}]
    return c

# F1: hard model condition bound to the observed parent fact `model` (facts.model == "BL22B")
w = World(); show("F1 hard condition on parent fact 'model'", run(w, FactsModel(w, hard_fact_contract("model"))), w)
# F2: identical request, condition bound to @title instead
w = World(); show("F2 same condition bound to @title", run(w, FactsModel(w, hard_fact_contract("@title"))), w)


def cheapest_contract(global_):
    c = hard_fact_contract("@title")
    c["objective"] = {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}], "global": global_, "quote": "cheapest"}
    return c

Q = "I need the cheapest BL22B headphones at or below 459 PHP, in stock."
# G1: 'cheapest' with global=True on a top-k search world
w = World(query=Q); show("G1 cheapest, objective.global=True", run(w, FactsModel(w, cheapest_contract(True))), w)
# G2: same, global omitted (defaults to True in optimum_ready)
c = cheapest_contract(True); del c["objective"]["global"]
w = World(query=Q); show("G2 cheapest, objective.global omitted", run(w, FactsModel(w, c)), w)
# G3: same with global=False
w = World(query=Q); show("G3 cheapest, objective.global=False", run(w, FactsModel(w, cheapest_contract(False))), w)
