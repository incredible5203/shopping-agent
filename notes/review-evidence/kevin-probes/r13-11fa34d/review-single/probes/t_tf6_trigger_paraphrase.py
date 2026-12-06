"""R13: same recorded-shape stockout world, fresh honest paraphrases of the TF6 conditional.
The trigger quote is always the request's own complete conditional sentence (honest encoding)."""
import copy
import t_tf6_trigger as T
from lib13 import MP, A
from harness import run, tf6_contract
import p_public_tf6 as P
BASE = "I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. "
RULE = "try another color of the same model before changing models"
CONDS = [
    "If that exact color/model disappears, keep the budget and stock requirement firm; " + RULE,              # recorded
    "If that exact color/model becomes unavailable, keep the budget and stock requirement firm; " + RULE,
    "If that exact color/model sells out, keep the budget and stock requirement firm; " + RULE,
    "If that exact color/model is no longer available, keep the budget and stock requirement firm; " + RULE,
    "If the red one disappears, keep the budget and stock requirement firm; " + RULE,
    "If it goes out of stock, keep the budget and stock requirement firm; " + RULE,
    "If that exact color/model disappears, keep all other requirements firm; " + RULE,
    "If that exact color/model disappears, don't relax the budget or stock requirement; " + RULE,
    "Should that exact color/model disappear, keep the budget and stock requirement firm; " + RULE,
]
def go(slot, cond):
    w = T.TF6W(stockout=True); w.query = BASE + cond + "."
    trig = {"kind": "selected_offer_loss", "quote": cond, "next_tier": 1}
    def build(world):
        c = tf6_contract(world); c["fallbacks"][0]["trigger"] = copy.deepcopy(trig); return c
    with MP():
        r = run(w, P.HonestTF6(w, build(w)), A[slot])
    return r, w
for slot in ("S0", "S1"):
    print("=====", slot)
    for cond in CONDS:
        r, w = go(slot, cond)
        print(f"  {w.outcome[:44]:44} steps={r.steps:2} | {cond[:90]}")
