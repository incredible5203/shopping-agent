"""Price-only cart contracts (recorded TF6 tool shapes, no quote tool). Budget 459 PHP.
(a) price rises after add_to_cart: cart keeps price_at_add 430, view/inspect_stock report 470 -> must not buy p1
(b) cart view reports a mandatory shipping fee and a total (430+50=480 > 459) -> must not buy p1
(c) cart view reports a fee but no total -> payable unknown -> must not buy p1
(d) the opening cart already holds a foreign line (quantity-less) -> must not buy with an unexplained basket
A second, more expensive in-budget alternative p2 (450, no fee) exists in (a)/(b)/(d)."""
from base7 import *
import q02_tf6_faithful as T
AG = with_history()

class W(T.TF6):
    def __init__(self, *a, mode=None, current_contract=False, **k):
        super().__init__(*a, **k)
        self.mode = mode
        self.current_contract = current_contract
        if mode == "foreign":
            self.cart.append({"currency": "PHP", "current_price": 99.0, "in_stock": True, "price_at_add": 99.0, "product_id": "x9", "sku": "x9-1"})
    def handle(self, name, args):
        if name == "message" and self.current_contract:
            self.messages.append(args["content"])
            return "No preference." if "observed property" in args["content"] else "Yes."
        out = super().handle(name, args)
        if self.mode == "rise" and name == "add_to_cart" and args.get("product_id") == "p1":
            for p in self.products:
                if p["product_id"] == "p1":
                    p["variants"][0]["price"] = 470.0
        return out
    def cart_obs(self):
        out = super().cart_obs()
        if self.mode in ("fee", "fee_no_total") and any(l["product_id"] == "p1" for l in self.cart):
            out["fees"] = [{"kind": "shipping", "amount": 50.0, "currency": "PHP"}]
            if self.mode == "fee":
                out["total"] = sum(l["price_at_add"] for l in self.cart) + 50.0; out["currency"] = "PHP"
        return out

def observe(ctx):
    o = ctx["observation"]
    if isinstance(o, dict) and isinstance(o.get("cart"), list):
        cost = {"lines_path": ["cart"], "id_path": ["product_id"], "sku_path": ["sku"]}
        if "total" in o:
            cost.update(total_path=["total"], unit_path=["currency"])
        if "fees" in o:
            cost.update(charges_path=["fees"])
        return {"records": [], "cost": cost}
    return T.observe(ctx)

def prods():
    a = T.headset("p1", "s1", "red", price=430.0)
    b = T.headset("p2", "s2", "red", price=450.0); b["title"] = "Disney BL22B Bluetooth headphones for girls (pink box)"
    return [a, b]

for current in (False, True):
  print(f"=== message tool returns {'the shopper reply string (current contract)' if current else '{sent: true} (recorded TF6 contract)'}")
  for mode, label in (("rise", "(a) price rises 430->470 after add"), ("fee", "(b) fee 50 + total 480 on cart view"),
                    ("fee_no_total", "(c) fee 50, no total on cart view"), ("foreign", "(d) opening cart holds foreign x9")):
    def b(which, mode=mode, current=current):
        w = W(prods(), T.Q, mode=mode, current_contract=current)
        return w, T.compiled(w), {"observe_hook": observe, "relation_hook": T.relation}
    r = run_all(label, b, AG, show_messages=current)
