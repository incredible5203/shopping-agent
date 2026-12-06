"""Debug X0: messages, telemetry outcome and guard feedback for price scenarios; plus a re-reading planner."""
import sys, copy, json
from common0 import *
from pw0 import PW
import hx0

def reread_after_change(w):
    # planner re-reads the changed SKU once after the change (inspect_stock), then behaves naturally (with removal)
    if w.fired and not any(c['name'] == 'inspect_stock' for c in w.calls[w.fired:]):
        return ('inspect_stock', {'product_id': {'h1-r': 'h1', 'h2-b': 'h2', 'h3-r': 'h3'}[w.chg_sku], 'sku': w.chg_sku})
    return remove_over(w)

V = sys.argv[1] if len(sys.argv) > 1 else 'v18'
for label, kw, extra in [
    ('R1 natural+remove', dict(added='absent', cart='new'), dict(pre_action=remove_over)),
    ('R1 reread+remove', dict(added='absent', cart='new'), dict(pre_action=reread_after_change)),
    ('R4 reread+remove', dict(added='old', cart='old', event='price_change'), dict(pre_action=reread_after_change)),
    ('D3 natural', dict(new=430, added='old', cart='old', event='price_change'), {}),
    ('D3 reread', dict(new=430, added='old', cart='old', event='price_change'), dict(pre_action=reread_after_change)),
]:
    w, s = run0(PW(**kw), V, **extra)
    ep = [(r.get('outcome'), r.get('step')) for r in [] ]
    print('[%s] %-20s -> %-20s steps=%d' % (V, label, w.outcome, len(w.calls)))
    print('     calls:', calls(w))
    for m in w.messages[-2:]: print('     msg>', m[:400].replace('\n', ' '))
    if s is not None:
        print('     diag:', [str(x)[:200] for x in list(getattr(s, 'constraint_diagnostics', []))[-3:]])
