"""R13: property comparisons next to a money clause (fresh forms). Hard property condition compiled honestly;
product satisfies it. v15/v13 vs v16/v14. B=buy."""
import lib13
from lib13 import A, MP
from test_single_six_remediation import run
from test_independent_family_contracts import World, product
A.update(lib13.load_prev())
CASES = [  # (query tail, field, op, value, unit, quote, product value)
    ("Buy one red widget within 100 credits and under 40 cm wide.", "width", "lt", 40, "cm", "under 40 cm wide", 30),
    ("Buy one red widget within 100 credits, at least 12 GB.", "capacity_gb", "ge", 12, "GB", "at least 12 GB", 16),
    ("Buy one red widget within 100 credits but no more than 2 kg.", "weight", "le", 2, "kg", "no more than 2 kg", 1.5),
    ("Buy one red widget within 100 credits and at most 3 years old.", "age", "le", 3, "years", "at most 3 years old", 1),
    ("Buy one red widget within 100 credits, under 40cm wide.", "width", "lt", 40, "cm", "under 40cm wide", 30),
    ("Buy one red widget within 100 credits; at least 5 stars.", "rating", "ge", 5, "stars", "at least 5 stars", 5),
]
for slot in ("S0p", "S0", "S1p", "S1"):
    row = []
    for query, field, op, value, unit, quote, actual in CASES:
        attrs = {"color": "red", field: {"value": actual, "unit": unit}}
        cond = {"id": "p", "field": field, "op": op, "value": value, "unit": unit, "hard": True, "quote": quote}
        w = World(products=[product(attributes=attrs)], constraints=[{"id": "color", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"}, cond])
        w.query = query + " Use at most four questions."
        with MP() as mp:
            try:
                _, events = run(A[slot], mp, w); row.append("B" if w.purchases else "-")
            except Exception as e:
                row.append("X")
    print(slot, " ".join(row))
for i, c in enumerate(CASES): print(f"  col{i}: {c[0]}")
