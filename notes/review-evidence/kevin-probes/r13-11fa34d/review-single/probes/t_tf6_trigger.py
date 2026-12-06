"""R13: recorded-shape TF6 (10-row search, {action,results,returned}) with the new optional
fallbacks[0].trigger={kind:'selected_offer_loss', quote:<complete conditional + permitted fallback>, next_tier:1}.
Interpretation adapter = Kevin's r12 HonestTF6 (r11 ScriptedModel + honest headset membership) + tf6_contract,
with only the trigger added (honest quote copied verbatim from the request). Read-only; no repo writes."""
import copy, json, sys
import lib13
from lib13 import A, MP
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-single/probes")
import p_public_tf6 as P   # module import prints nothing (main guarded)
from harness import run, tf6_contract

Q = P.TF6["query"]
HONEST = Q[Q.index("If that exact"):].rstrip(".")
assert Q.count(HONEST) == 1

def contract_with(trigger, query=None):
    def build(world):
        c = tf6_contract(world)
        if trigger is not None:
            c["fallbacks"][0]["trigger"] = copy.deepcopy(trigger)
        return c
    return build

class TF6W(P.RealTF6):
    """Adds negative-twin knobs to Kevin's recorded-shape world."""
    def __init__(self, *a, others_out=False, others_price=None, event_target=None, extra_red=False, red_out_at_start=False, **k):
        super().__init__(*a, **k)
        self.event_target = event_target
        bl = [r for r in self.rows if "BL22B" in r["title"] and r["sku"] != "4547174329-4"]
        if others_out:
            for r in bl: self.stock[r["sku"]] = False
        if others_price is not None:
            for r in bl: r["price"] = others_price
        if extra_red:
            red = copy.deepcopy(self.rows[0]); red["product_id"] = "9999999999999999999"; red["sku"] = "4547174329-9"
            self.rows.insert(5, red); self.stock[red["sku"]] = True; P.COLORS[red["sku"]] = "red"
        if red_out_at_start:
            self.stock["4547174329-4"] = False
    def handle(self, name, a):
        out = super().handle(name, a)
        if name == "add_to_cart" and self.event_target and a.get("sku") == "4547174329-4":
            # an event that does NOT describe loss of the selected red offer
            out["market_event"] = {"contract_version": "oro_event_v3", "currency": "PHP", "in_stock_after": False, "in_stock_before": True,
                                   "kind": "stockout", "new_price": None, "old_price": 459.0, "target": dict(self.event_target)}
        return out

def go(slot, trigger, limit=30, query=None, **kw):
    w = TF6W(**kw); w.max_steps = limit
    if query: w.query = query
    with MP():
        r = run(w, P.HonestTF6(w, contract_with(trigger)(w)), A[slot])
    return r, w

def show(label, r, w):
    print(f"  {label:58} {w.outcome}")
    print(f"      steps={r.steps} infer={r.inference} msgs={len(w.messages)} blocked={sorted(set(b for b in r.blocked if b))}")
    print(f"      calls={r.calls}")
    for m in w.messages: print("      MSG:", m[:300])

T = {"kind": "selected_offer_loss", "quote": HONEST, "next_tier": 1}
if __name__ == "__main__":
    print("honest trigger quote:", json.dumps(HONEST))
    for slot in ("S0", "S1"):
        print("=====", slot)
        show("(P0) stockout, NO trigger (baseline)", *go(slot, None, stockout=True))
        show("(P1) stockout + honest trigger", *go(slot, T, stockout=True))
        show("(P1q) stockout + trigger quote incl. final period", *go(slot, dict(T, quote=HONEST+"."), stockout=True))
        print("  sweep (P1):", " ".join(f"{n}:{'B' if go(slot, T, limit=n, stockout=True)[1].orders else '-'}" for n in range(10, 31, 2)))
        # negative twins
        show("(N1) stockout + trigger next_tier=2", *go(slot, dict(T, next_tier=2), stockout=True))
        show("(N1b) stockout + trigger next_tier='1' (string)", *go(slot, dict(T, next_tier="1"), stockout=True))
        show("(N1c) stockout + trigger next_tier=0", *go(slot, dict(T, next_tier=0), stockout=True))
        show("(N2) trigger, NO stockout (red stays)", *go(slot, T))
        show("(N2b) trigger, event names another SKU, red stays", *go(slot, T, event_target={"product_id": "3704520688053462282", "sku": "4547174329-3"}))
        show("(N3) stockout + trigger, other BL22B out of stock", *go(slot, T, stockout=True, others_out=True))
        show("(N3b) stockout + trigger, other BL22B at 499 (>459)", *go(slot, T, stockout=True, others_price=499.0))
        show("(N4) stockout + trigger, visible 2nd red BL22B in stock", *go(slot, T, stockout=True, extra_red=True))
        show("(N5) trigger, red already out of stock at search", *go(slot, T, red_out_at_start=True))
        show("(N6) trigger kind wrong ('global_absence')", *go(slot, dict(T, kind="global_absence"), stockout=True))
