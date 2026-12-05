"""Literal money unit from the request vs listing currency code (no conversion table by design)."""
from harness import World, ScriptedModel, tf6_contract, run
Q = "I need headphones at or below ₱459, in stock. I strongly prefer the red BL22B. If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models."
for unit in ["PHP", "₱"]:
    w = World(query=Q); c = tf6_contract(w); c["rules"]["money_unit"] = unit
    r = run(w, ScriptedModel(w, c))
    print(f"money_unit={unit!r}: outcome={r.outcome} used={r.steps} calls={r.calls}")
