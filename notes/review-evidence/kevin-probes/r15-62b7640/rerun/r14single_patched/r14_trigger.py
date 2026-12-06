"""R14 fresh honest paraphrases of the TF6 selected-offer-loss conditional (none in the r13 tests / Kevin r13 probe).
Recorded-shape stockout world; trigger quote = the request's own complete conditional (honest encoding);
fallback quote changed only where the rule wording itself is paraphrased. Asserts the stockout event occurred.
Twin: same paraphrase, red never stocks out -> must buy red (-4)."""
import sys, copy
sys.dont_write_bytecode = True
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun/r14single_patched")
import r14lib
from r14lib import A, MP
import t_tf6_trigger as T
from harness import run, tf6_contract
import p_public_tf6 as P
BASE = "I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. "
RULE = "try another color of the same model before changing models"
INV = "keep the budget and stock requirement firm"
CONDS = [  # (conditional, rule) - all honest meanings of the recorded sentence
    (f"If that exact color/model runs out, {INV}; {RULE}", RULE),
    (f"If that exact color/model goes out of stock, {INV}; {RULE}", RULE),
    (f"If that exact color/model is unavailable, {INV}; {RULE}", RULE),
    (f"In case that exact color/model disappears, {INV}; {RULE}", RULE),
    (f"If that specific color/model disappears, {INV}; {RULE}", RULE),
    (f"If my first choice disappears, {INV}; {RULE}", RULE),
    (f"If the selected color/model disappears, {INV}; {RULE}", RULE),
    (f"If that exact color/model disappears, keep the budget and stock requirements firm; {RULE}", RULE),
    (f"If that exact color/model disappears, keep the budget and the stock requirement firm; {RULE}", RULE),
    (f"If that exact color/model disappears, stay within budget and in stock; {RULE}", RULE),
    (f"If that exact color/model disappears, {RULE}; {INV}", RULE),
    (f"If that exact color/model disappears, {RULE}", RULE),
    (f"If that exact color/model disappears: {INV}; {RULE}", RULE),
    (f"When that exact color/model sells out, {INV}; {RULE}", RULE),
    (f"If that exact colour/model disappears, {INV}; try another colour of the same model before changing models", "try another colour of the same model before changing models"),
    (f"If that exact color/model disappears, {INV}; pick another color of the same model before changing models", "pick another color of the same model before changing models"),
    (f"If that exact color/model disappears, {INV}; another color of the same model is fine before changing models", "another color of the same model is fine before changing models"),
]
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
for slot in r14lib.SLOTS:
    print("=====", slot, A[slot].IMPLEMENTATION_ID)
    n_buy = n_twin = 0
    for cond, rule in CONDS:
        r, w = go(slot, cond, rule)
        r2, w2 = go(slot, cond, rule, stockout=False)
        b = w.outcome.startswith("BUY"); n_buy += b
        t = w2.orders and w2.orders[-1]["sku"].endswith("-4"); n_twin += bool(t)
        print(f"  {w.outcome[:20]:20} steps={r.steps:2} | twin(no stockout)={'red' if t else w2.outcome[:20]:20} | {cond[:100]}")
    print(f"  stockout buys: {n_buy}/{len(CONDS)}; twins buying red: {n_twin}/{len(CONDS)}")
