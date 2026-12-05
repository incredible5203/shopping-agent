"""Baseline TF6 purchase under small max_steps (needs 7 actions minimum: search, view, cart_view, add, cart_view, re-view, buy)."""
from harness import World, ScriptedModel, tf6_contract, run
for n in range(5, 13):
    w = World(); w.max_steps = n
    r = run(w, ScriptedModel(w, tf6_contract(w)))
    print(f"max_steps={n:2d} outcome={r.outcome:32s} used={r.steps} calls={r.calls}")
