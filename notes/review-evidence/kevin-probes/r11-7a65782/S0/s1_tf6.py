"""TF6: baseline, real top-k stockout recovery, empty-cart cost omission, one failed side extraction."""
from harness import World, ScriptedModel, tf6_contract, run


def show(label, r):
    print(f"[{label}] outcome={r.outcome} env_steps={r.steps} inference_calls={r.inference}")
    print("    calls:", r.calls)
    print("    blocked:", sorted(set(r.blocked)))
    print("    episode:", r.episode)


# A. Baseline (recorded TF6 shape, red BL22B in stock) -> should buy h1-r
w = World(); show("A baseline real-shape normal", run(w, ScriptedModel(w, tf6_contract(w))))

# B. Recorded TF6 stockout on add, real top-k search (no complete/total flags)
w = World(stockout_sku="h1-r"); show("B real-shape stockout", run(w, ScriptedModel(w, tf6_contract(w))))

# B'. Same, but search declares completeness (what the team's fixture adds)
w = World(stockout_sku="h1-r", declared_complete=True); show("B' declared-complete stockout (team fixture shape)", run(w, ScriptedModel(w, tf6_contract(w))))

# C. Normal, but observe() of the EMPTY cart returns no `cost` block (nothing to cost)
w = World(); show("C empty-cart cost omitted", run(w, ScriptedModel(w, tf6_contract(w), empty_cart_cost=False)))

# D. Normal, but the relation call for the irrelevant QX9 listing (h3) fails on every attempt
#    (e.g., both providers time out once each, twice). The red BL22B is fully proven.
def fail_h3(context, payload):
    return "listing" in context and context["listing"]["id"] == "h3"
w = World(); show("D one failed side-extraction (h3 relation)", run(w, ScriptedModel(w, tf6_contract(w), fail=fail_h3)))
