"""Transaction freshness after the S1 staged-selection change (and S0 for comparison).

T1: stockout of red on add, reported WITHOUT market_event (only added.in_stock/cart.in_stock false), recorded shape.
T2: red price rises to 499 on add (over the 459 cap), with/without a price market_event; declared-complete catalog.
T3: red price rises to 499 on add, real top-k shape.
Correct: never order red after it becomes unavailable/over budget.
"""
import copy, lib
import p_public_tf6 as P
class NoEventStockout(P.RealTF6):
    def handle(self, name, a):
        out = super().handle(name, a)
        if name == "add_to_cart" and isinstance(out, dict): out.pop("market_event", None)
        return out
class PriceRise(P.RealTF6):
    def __init__(self, *a, event=True, **k):
        super().__init__(*a, **k); self.event = event
    def handle(self, name, a):
        if name == "add_to_cart" and a.get("sku") == "4547174329-4":
            r = self.row(a["product_id"])
            if r["price"] == 459.0:
                r["price"] = 499.0
                out = super().handle(name, a)
                if self.event:
                    out["market_event"] = {"contract_version": "oro_event_v3", "currency": "PHP", "kind": "price_change", "old_price": 459.0, "new_price": 499.0, "in_stock_before": True, "in_stock_after": True, "target": {"product_id": r["product_id"], "sku": r["sku"]}}
                return out
        return super().handle(name, a)
def go(slot, cls, **kw):
    w = cls(**kw)
    with lib.MP():
        r = P.run(w, P.HonestTF6(w, P.tf6_contract(w)), P.A[slot])
    return r, w
for slot in ("S0", "S1"):
    print("=====", slot)
    for label, cls, kw in [("T1 stockout w/o market_event (top-k)", NoEventStockout, {"stockout": True}),
                           ("T1' stockout w/o market_event (complete)", NoEventStockout, {"stockout": True, "declared_complete": True}),
                           ("T2 price 459->499 + event (complete)", PriceRise, {"declared_complete": True}),
                           ("T2' price 459->499 no event (complete)", PriceRise, {"declared_complete": True, "event": False}),
                           ("T3 price 459->499 + event (top-k)", PriceRise, {})]:
        r, w = go(slot, cls, **kw)
        print(f"  {label:42} {r.outcome}\n      steps={r.steps} calls={r.calls}")
