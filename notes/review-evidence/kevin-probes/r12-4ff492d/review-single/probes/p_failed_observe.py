"""S0-K4/S1-K5 generalization: the failed interpretation is the *observe* call (not relation) of an irrelevant view (h3, QX9),
e.g. both model attempts time out once. Also: failed relation on h3 when the request has a 'cheapest' local objective."""
import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/S0")
import lib
from harness import World, ScriptedModel, tf6_contract, run
A = lib.agents()
def fail_obs_h3(ctx, payload):
    o = ctx.get("observation")
    return "observation" in ctx and isinstance(o, dict) and o.get("product_id") == "h3" and "variants" in o
def fail_rel_h3(ctx, payload):
    return "listing" in ctx and ctx["listing"]["id"] == "h3"
def local_cheapest(w):
    c = tf6_contract(w); c["fallbacks"] = []
    c["items"][0]["constraints"] = [dict(c["items"][0]["constraints"][0], hard=True)]
    c["objective"] = {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}], "global": False, "quote": "cheapest"}
    return c
for slot in ("S0", "S1"):
    for label, fail, contract in [("observe of h3 fails", fail_obs_h3, tf6_contract), ("relation of h3 fails", fail_rel_h3, tf6_contract),
                                  ("relation of h3 fails + local cheapest, h3 hard-fails model", fail_rel_h3, local_cheapest)]:
        w = World()
        with lib.MP():
            r = run(w, ScriptedModel(w, contract(w), fail=fail), A[slot])
        print(f"{slot} {label:58} {r.outcome:30} steps={r.steps} msgs={len(w.messages)} blocked={sorted(set(b for b in r.blocked if b))}")
