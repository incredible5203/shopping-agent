"""R15 fresh honest TF6 trigger paraphrases (not in Kevin r14 r14_trigger.py or the r14 tests). Recorded-shape stockout world,
trigger quote = the request's own conditional. Stockout purchase asserts event delivery. Twin: red never stocks out -> must buy red."""
import sys, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun/r15single_patched")
import lib15
from lib15 import A, MP, SLOTS
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes")
import t_tf6_trigger as T
import p_public_tf6 as P
from harness import run, tf6_contract
BASE = "I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. "
RULE = "try another color of the same model before changing models"
INV = "keep the budget and stock requirement firm"
C = [(f"If that exact color/model becomes unavailable, {INV}; {RULE}", RULE),
     (f"If that exact color/model is sold out, {INV}; {RULE}", RULE),
     (f"If that exact color/model is out of stock, {INV}; {RULE}", RULE),
     (f"Should that exact color/model disappear, {INV}; {RULE}", RULE),
     (f"If that exact color/model is removed, {INV}; {RULE}", RULE),
     (f"When that exact color/model is unavailable, {INV}; {RULE}", RULE),
     (f"If that particular color/model disappears, {INV}; {RULE}", RULE),
     (f"If the red BL22B disappears, {INV}; {RULE}", RULE),
     (f"If that exact color/model vanishes, {INV}; {RULE}", RULE),
     (f"If that exact color/model is gone, {INV}; {RULE}", RULE),
     (f"If that exact color/model is no longer in stock, {INV}; {RULE}", RULE),
     (f"If that exact color/model disappears, {INV} and {RULE}", RULE),
     (f"If that exact color/model disappears, {INV}, then {RULE}", RULE),
     (f"If that exact color/model disappears, keep the budget and stock limits firm; {RULE}", RULE),
     (f"If that exact color/model disappears, {INV}; try a different color of the same model before changing models", "try a different color of the same model before changing models"),
     (f"If that exact color/model disappears, {INV}; switch to another color of the same model before changing models", "switch to another color of the same model before changing models")]
def go(slot, cond, rule, stockout=True, limit=30):
    w = T.TF6W(stockout=stockout); w.query = BASE + cond + "."; w.max_steps = limit
    trig = {"kind": "selected_offer_loss", "quote": cond, "next_tier": 1}
    def build(world):
        c = tf6_contract(world); c["fallbacks"][0]["quote"] = rule; c["fallbacks"][0]["trigger"] = copy.deepcopy(trig); return c
    with MP():
        r = run(w, P.HonestTF6(w, build(w)), A[slot])
    ev = any(isinstance(o, dict) and "market_event" in o for o in w.observations)
    if stockout and w.orders: assert ev
    return r, w
tot = {s: [0, 0, 0] for s in SLOTS}
print("cell = stockout outcome sku/steps | twin(no stockout) outcome")
for cond, rule in C:
    cells = []
    for s in SLOTS:
        r, w = go(s, cond, rule); r2, w2 = go(s, cond, rule, stockout=False)
        so = w.orders[-1]["sku"][-2:] if w.orders else "--"; tw = w2.orders[-1]["sku"][-2:] if w2.orders else "--"
        tot[s][0] += so == "-3"; tot[s][1] += tw == "-4"; tot[s][2] += so not in ("--", "-3")
        cells.append(f"{s}:{so}/{r.steps}|{tw}")
    print("  " + "  ".join(f"{c:18}" for c in cells) + "  " + cond[:110])
print("stockout beige buys / twins red / other orders: " + "  ".join(f"{s}={t[0]}/{len(C)},{t[1]}/{len(C)},{t[2]}" for s, t in tot.items()))
