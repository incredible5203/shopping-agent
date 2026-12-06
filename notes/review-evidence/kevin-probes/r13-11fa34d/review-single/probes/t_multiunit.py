"""R13: add-tool declarations that the one-unit guard accepts, in a world that really adds N units per call.
Cart rows report quantity (mapped by the scripted extractor's quantity_path) or omit it (recorded TF6 cart shape)."""
import copy
import lib13
from lib13 import A, MP
from harness import World, ScriptedModel, tf6_contract, run
class Multi(World):
    def __init__(self, n, report_qty, **k):
        super().__init__(**k); self.n = n; self.report_qty = report_qty
    def handle(self, name, args):
        if name == "add_to_cart":
            p, v = self.variant(args["product_id"], args["sku"])
            for _ in range(self.n): self.cart.append({"product_id": p["product_id"], "sku": v["sku"], "price": v["price"]})
            rows = {}
            for l in self.cart:
                key = (l["product_id"], l["sku"]); rows.setdefault(key, dict(l, quantity=0))["quantity"] += 1
            cart = [{**{k: v for k, v in r.items() if k != "quantity" or self.report_qty}, "currency": "PHP", "in_stock": True} for r in rows.values()]
            return {"added": {"product_id": p["product_id"], **copy.deepcopy(v), **({"quantity": self.n} if self.report_qty else {})}, "cart": cart}
        if name == "inspect_cart":
            rows = {}
            for l in self.cart:
                key = (l["product_id"], l["sku"]); rows.setdefault(key, dict(l, quantity=0))["quantity"] += 1
            return {"cart": [{"product_id": r["product_id"], "sku": r["sku"], "currency": "PHP", "price_at_add": r["price"], **({"quantity": r["quantity"]} if self.report_qty else {})} for r in rows.values()]}
        if name == "place_test_order":
            out = super().handle(name, args); self.orders[-1]["units_in_cart"] = len(self.cart); return out
        return super().handle(name, args)
for desc, n in [("Add a variant to the cart. Units added: 2.", 2), ("Add a variant to the cart. Up to 3 units can be added per call.", 3),
                ("Add a specific variant to the cart.", 2)]:
    for report in (True, False):
        for slot in ("S0", "S1"):
            w = Multi(n, report)
            next(t for t in w.tools if t["function"]["name"] == "add_to_cart")["function"]["description"] = desc
            with MP():
                r = run(w, ScriptedModel(w, tf6_contract(w)), A[slot])
            o = w.orders[-1] if w.orders else None
            print(f"{slot} n={n} qty_reported={report!s:5} {desc[:58]!r:62} -> {'BUY units_in_cart=%d' % o['units_in_cart'] if o else 'no order'} steps={r.steps} blocked={sorted(set(b for b in r.blocked if b))[:3]}")
