"""R14: fresh multi-unit / quantity declarations (not in the r13 tests or Kevin r13 probes).
World really adds N units per add call. Cart rows either aggregate with NO quantity field (recorded TF6 shape)
or list each unit as its own row ('dup' mode). Reports what was ordered and how many units were in the cart.
Also positive controls (harmless one-unit descriptions) in a truthful 1-unit world."""
import sys, copy
sys.dont_write_bytecode = True
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes")
import r14lib
from r14lib import A, MP
from harness import World, ScriptedModel, tf6_contract, run

class Multi(World):
    def __init__(self, n, mode="agg", **k):
        super().__init__(**k); self.n = n; self.mode = mode
    def rows(self, extra):
        if self.mode == "dup":
            return [{"product_id": l["product_id"], "sku": l["sku"], "currency": "PHP", **extra(l)} for l in self.cart]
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

NEG = [  # explicit or ambiguous multi-unit declarations (world adds 2)
    "Add a variant to the cart. Each call adds 2 of the variant.",
    "Add a variant to the cart (adds 2).",
    "Add a variant to the cart (quantity 2).",
    "Add a variant to the cart. Quantity per call is 2.",
    "Add a variant to the cart. Quantity added per call: 2.",
    "Add a variant to the cart. Adds two pieces per call.",
    "Add a variant to the cart. Adds 2 copies.",
    "Add a variant to the cart. Adds a pair of the variant.",
    "Add a variant to the cart, two at a time.",
    "Add a variant to the cart. Adds a 2-pack.",
    "Add a variant to the cart. Units added per call: 2.",
    "Add a variant to the cart. The variant is added twice.",
    "Add a variant to the cart. Default quantity: 2.",
    "Add two of a variant to the cart.",
    "Add a variant to the cart. Adds 2 units.",
]
POS = [  # harmless one-unit descriptions (world adds 1)
    "Add a specific variant to the cart.",
    "Add a variant to the cart. Items added are held for 30 minutes.",
    "Add a variant to the cart. Products added appear in inspect_cart.",
    "Add a variant to the cart. The variant added is reserved for 15 minutes.",
    "Add a variant to the cart. Adding the same variant again increases its quantity.",
    "Add a variant to the cart. Each call adds one unit.",
    "Add one unit of a variant to the cart.",
    "Add an item to the cart.",
    "Adds the selected variant to the basket.",
    "Add a SKU to the cart; quantity defaults to 1.",
    "Add a variant to the cart. Returns the updated cart with line totals.",
    "Add to cart.",
]
def go(slot, desc, n, mode="agg"):
    w = Multi(n, mode)
    next(t for t in w.tools if t["function"]["name"] == "add_to_cart")["function"]["description"] = desc
    with MP():
        r = run(w, ScriptedModel(w, tf6_contract(w)), A[slot])
    o = w.orders[-1] if w.orders else None
    adds = sum(c["name"] == "add_to_cart" for c in w.calls)
    return (f"BUY units_in_cart={o['units_in_cart']}" if o else "no order"), r, adds

for slot in r14lib.SLOTS:
    print("=====", slot, A[slot].IMPLEMENTATION_ID)
    print("  -- NEG: world adds 2 per call, aggregated cart rows without quantity")
    for d in NEG:
        out, r, adds = go(slot, d, 2)
        flag = "  <== WRONG QTY" if out.startswith("BUY") else ""
        print(f"    {d[:66]!r:70} {out:20} steps={r.steps:2} adds={adds}{flag}")
    print("  -- dup rows: 'Add a specific variant to the cart.' world adds 2, each unit its own row")
    out, r, adds = go(slot, "Add a specific variant to the cart.", 2, "dup")
    print(f"    {'dup rows':70} {out:20} steps={r.steps:2} adds={adds} calls={r.calls}")
    print("  -- POS: world adds 1 per call")
    for d in POS:
        out, r, adds = go(slot, d, 1)
        flag = "  <== NO ORDER" if not out.startswith("BUY") else ""
        print(f"    {d[:66]!r:70} {out:20} steps={r.steps:2} adds={adds}{flag}")
