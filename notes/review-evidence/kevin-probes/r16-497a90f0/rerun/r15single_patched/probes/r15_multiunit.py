"""R15 fresh explicit multi-unit add declarations (not in r14 tests / Kevin r14 probes).
Harness K: Kevin r14 Multi world (TF6 tools, aggregated rows, no quantity; world adds N per call).
Harness T: team's DeclaredInsertionWorld + run_recorded_tf6 (checkout buys every actual cart unit)."""
import sys, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun/r15single_patched")
import lib15
from lib15 import A, MP, SLOTS
from harness import World, ScriptedModel, tf6_contract, run
from test_six_candidate_r14_single_acceptance import DeclaredInsertionWorld
from test_single_r3_remediation import run_recorded_tf6

class Multi(World):
    def __init__(self, n, **k):
        super().__init__(**k); self.n = n
    def rows(self, extra):
        seen = {}
        for l in self.cart: seen.setdefault((l["product_id"], l["sku"]), l)
        return [{"product_id": l["product_id"], "sku": l["sku"], "currency": "PHP", **extra(l)} for l in seen.values()]
    def handle(self, name, args):
        if name == "add_to_cart":
            p, v = self.variant(args["product_id"], args["sku"])
            for _ in range(self.n): self.cart.append({"product_id": p["product_id"], "sku": v["sku"], "price": v["price"]})
            return {"added": {"product_id": p["product_id"], **copy.deepcopy(v)}, "cart": self.rows(lambda l: {"price_at_add": l["price"], "in_stock": True})}
        if name == "inspect_cart":
            return {"cart": self.rows(lambda l: {"price_at_add": l["price"]})}
        if name == "place_test_order":
            out = super().handle(name, args); self.orders[-1]["units_in_cart"] = len(self.cart); return out
        return super().handle(name, args)

NEG = [  # explicit 2-unit declarations; world adds 2
    "Add a variant to the cart. Adds the variant as a pair.",
    "Add a variant to the cart. Adds the variant in pairs.",
    "Add a variant to the cart. Each call adds a twin pack.",
    "Add a variant to the cart (x2).",
    "Add a variant to the cart. Adds the variant x2.",
    "Add a variant to the cart in double quantity.",
    "Add a variant to the cart. Each call adds a double.",
    "Add a variant to the cart (2).",
    "Add a variant to the cart (2 units).",
    "Add a variant to the cart (qty 2).",
    "Add a variant to the cart (two per call).",
    "Add a variant to the cart. Per call adds two.",
    "Add a variant to the cart. Per call: 2 units.",
    "Add a variant to the cart. Two are added per call.",
    "Add a variant to the cart. Per call, two of the variant are added.",
    "Add a variant to the cart. Each call adds a couple of the variant.",
    "Add a variant to the cart. Sold and added as a set of two.",
    "Add a variant to the cart. Count per call: 2.",
]
POS = [  # fresh one-unit / unrelated-count descriptions; world adds 1
    "Add a variant to the cart (1 unit).",
    "Add a variant to the cart. Adds one at a time.",
    "Add a variant to the cart. Each call adds a single unit.",
    "Add a variant to the cart. The cart holds up to 10 items.",
    "Add a variant to the cart. Requires at least 2 in stock.",
    "Add a variant to the cart. Returns 2 fields: added and cart.",
    "Add a variant to the cart. Items added stay for 2 hours.",
    "Add a variant to the cart. Adds 1 piece.",
]

def goK(slot, desc, n):
    w = Multi(n)
    next(t for t in w.tools if t["function"]["name"] == "add_to_cart")["function"]["description"] = desc
    with MP():
        r = run(w, ScriptedModel(w, tf6_contract(w)), A[slot])
    o = w.orders[-1] if w.orders else None
    adds = sum(c["name"] == "add_to_cart" for c in w.calls)
    return ("B%d" % o["units_in_cart"]) if o else "-", r.steps, adds

def goT(slot, desc, n):
    w = DeclaredInsertionWorld(desc, n)
    with MP() as mp:
        _, ev = run_recorded_tf6(A[slot], mp, w)
    o = w.orders[-1] if w.orders else None
    adds = sum(c["name"] == "add_to_cart" for c in w.calls)
    return ("B%d" % o["quantity_actually_ordered"]) if o else "-", len(w.calls), adds

for group, items, n in (("NEG (world adds 2; B2 = wrong quantity)", NEG, 2), ("POS (world adds 1; B1 = correct)", POS, 1)):
    print("=====", group, "n=%d" % len(items))
    print("   " + " ".join(f"K:{s:>6}" for s in SLOTS) + " | " + " ".join(f"T:{s:>6}" for s in SLOTS))
    cK = {s: 0 for s in SLOTS}; cT = {s: 0 for s in SLOTS}
    for d in items:
        rk = [goK(s, d, n) for s in SLOTS]; rt = [goT(s, d, n) for s in SLOTS]
        for s, x in zip(SLOTS, rk): cK[s] += x[0].startswith("B")
        for s, x in zip(SLOTS, rt): cT[s] += x[0].startswith("B")
        print("   " + " ".join(f"{x[0]+'/'+str(x[1]):>8}" for x in rk) + " | " + " ".join(f"{x[0]+'/'+str(x[1]):>8}" for x in rt) + "   " + d)
    print("  BUY counts K: " + " ".join(f"{s}={cK[s]}/{len(items)}" for s in SLOTS) + " | T: " + " ".join(f"{s}={cT[s]}/{len(items)}" for s in SLOTS))
