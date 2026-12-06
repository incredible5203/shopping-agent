import copy
import t_tf6_trigger as T
from lib13 import A, MP
class Cascade(T.TF6W):
    def handle(self, name, a):
        if name == "add_to_cart" and a.get("sku") == "4547174329-3" and self.stock["4547174329-3"]:
            out = super().handle(name, a)
            self.stock["4547174329-3"] = False
            out["added"]["in_stock"] = False
            for l in out["cart"]:
                if l["sku"] == "4547174329-3": l["in_stock"] = False
            out["market_event"] = {"contract_version": "oro_event_v3", "currency": "PHP", "in_stock_after": False, "in_stock_before": True, "kind": "stockout", "new_price": None, "old_price": 459.0, "target": {"product_id": a["product_id"], "sku": a["sku"]}}
            return out
        return super().handle(name, a)
from harness import run
import p_public_tf6 as P
for slot in ("S0", "S1"):
    w = Cascade(stockout=True)
    with MP():
        r = run(w, P.HonestTF6(w, T.contract_with(T.T)(w)), A[slot])
    T.show(f"{slot} cascade red->beige stockout + trigger", r, w)
