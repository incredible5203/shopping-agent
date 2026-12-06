"""R14: full step-limit sweep (every integer 1..30) on the recorded-shape TF6 world.
(a) plain purchase; (b) stockout + honest selected_offer_loss trigger; (c) stockout without trigger;
(d) stockout + trigger with declared complete search (control). Asserts the stockout event actually
occurred in every triggered run that buys (event/read twin rule). Read-only; no repo writes."""
import sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes")
import t_tf6_trigger as T
from lib13 import A

def label(slot, trig, stockout, limit, **kw):
    r, w = T.go(slot, trig, limit=limit, stockout=stockout, **kw)
    ev = any(isinstance(o, dict) and "market_event" in o for o in w.observations)
    if w.orders and stockout:
        assert ev, "bought in stockout world without the event having occurred"
    sku = w.orders[-1]["sku"][-2:] if w.orders else "--"
    return sku, r, w, ev

for slot in ("S0", "S1"):
    print("=====", slot, A[slot].IMPLEMENTATION_ID)
    for name, trig, so, kw in [("(a) plain", None, False, {}), ("(a') plain + trigger", T.T, False, {}),
                               ("(b) stockout + honest trigger", T.T, True, {}),
                               ("(c) stockout, no trigger", None, True, {}),
                               ("(d) stockout + trigger + declared complete", T.T, True, {"declared_complete": True})]:
        row, first = [], None
        for n in range(1, 31):
            sku, r, w, ev = label(slot, trig, so, n, **kw)
            row.append(f"{n}:{sku}")
            if sku != "--" and first is None: first = (n, r.steps, r.inference, w.outcome)
        nonmono = [x for x in row if x.endswith("--") and first and int(x.split(":")[0]) > first[0]]
        print(f"  {name:44} min={first[0] if first else None} first={first}")
        print("     ", " ".join(row))
        if nonmono: print("      NON-MONOTONE (fails above minimum):", nonmono)
