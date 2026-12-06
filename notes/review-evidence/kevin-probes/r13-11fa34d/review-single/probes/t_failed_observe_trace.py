import lib13
from lib13 import A, MP
from harness import World, ScriptedModel, tf6_contract, run
def fail_obs_h3(ctx, payload):
    o = ctx.get("observation")
    return "observation" in ctx and isinstance(o, dict) and o.get("product_id") == "h3" and "variants" in o
for slot in ("S0","S1"):
    w = World()
    with MP():
        r = run(w, ScriptedModel(w, tf6_contract(w), fail=fail_obs_h3), A[slot])
    print(slot, r.outcome, "steps", r.steps, "infer", r.inference)
    print("  calls:", [(c["name"], c["args"].get("product_id")) for c in w.calls])
    print("  blocked:", r.blocked[:5], "episode:", r.episode)
