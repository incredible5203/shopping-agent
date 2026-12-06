"""R13: approval replies that restate the budget. World(approval=True), query 'Buy one red widget within 100 credits.
Ask for approval before buying...', price 30. Team TraceProxy interpretation (answer True with the reply as quote).
Compares v15/v13 (S0p/S1p) to v16/v14 (S0/S1)."""
import lib13
from lib13 import A, MP
from test_single_six_remediation import run
from test_independent_family_contracts import World, product
A.update(lib13.load_prev())
REPLIES = ["Yes please, at most 100 credits.", "Yes, please, at most 100 credits.", "Yes! At most 100 credits.", "Yes - at most 100 credits.", "Yes, go ahead; my cap is 100 credits.", "Yes, that is under my 100 credits limit.", "Yep, at most 100 credits.", "Absolutely, at most 100 credits.", "Please buy it, at most 100 credits.", "Yes, buy it within 100 credits."]


for slot in ("S0p", "S0", "S1p", "S1"):
    row = []
    for reply in REPLIES:
        w = World(products=[product(price=30)], approval=True)
        w.shopper = lambda m, reply=reply: reply
        with MP() as mp:
            try:
                run(A[slot], mp, w)
                row.append(("B" if w.purchases else "-") + str(w.reply_count))
            except Exception as e:
                row.append("X:" + type(e).__name__)
    print(f"{slot:4} " + " ".join(f"{c:>4}" for c in row))
for i, r in enumerate(REPLIES): print(f"  col{i}: {r!r}")
