"""R15 TF6 recorded shape (10-row search {action,results,returned}), every step limit 1..30, old v17/v15 vs new v18/v16.
(a) plain; (b) stockout + honest selected_offer_loss trigger (quote = request's own conditional); (c) stockout, no trigger.
Event delivery asserted for every stockout purchase; event kind 'stock' (documented enum price|stock|store)."""
import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun/r15single_patched")
import lib15
from lib15 import A, MP, SLOTS
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes")
import t_tf6_trigger as T
import p_public_tf6 as P
from harness import run
def go(slot, trig, limit, stockout):
    w = T.TF6W(stockout=stockout); w.max_steps = limit
    with MP():
        r = run(w, P.HonestTF6(w, T.contract_with(trig)(w)), A[slot])
    ev = any(isinstance(o, dict) and "market_event" in o for o in w.observations)
    if w.orders and stockout: assert ev, "stockout purchase without delivered event"
    return r, w, ev
for slot in SLOTS:
    print("=====", slot, A[slot].IMPLEMENTATION_ID)
    for name, trig, so in [("(a) plain", None, False), ("(b) stockout + honest trigger", T.T, True), ("(c) stockout, no trigger", None, True)]:
        row, first = [], None
        for n in range(1, 31):
            r, w, ev = go(slot, trig, n, so)
            sku = w.orders[-1]["sku"][-2:] if w.orders else "--"
            row.append(f"{n}:{sku}")
            if sku != "--" and first is None: first = (n, r.steps, r.inference, w.outcome[:60], "event" if ev else "no-event")
        nonmono = [x for x in row if x.endswith("--") and first and int(x.split(":")[0]) > first[0]]
        r30, w30, ev30 = go(slot, trig, 30, so)
        print(f"  {name:32} min={first[0] if first else None} first={first} | at30: steps={r30.steps} infer={r30.inference} event={ev30} {w30.outcome[:40]}")
        print("     ", " ".join(row))
        if nonmono: print("      NON-MONOTONE:", nonmono)
