"""X1 version of p0_events.py (same fresh variants). Planner: Kevin's hx1.TModel by X1's own belief ('natural');
'force-beige' forces beige as target once the event was delivered. Usage: p1_events.py v16|v15"""
import sys, copy
from common1 import *

EV3 = {'contract_version': 'oro_event_v3', 'kind': 'stockout', 'in_stock_before': True, 'in_stock_after': False, 'new_price': None, 'currency': 'PHP'}
DROP = object()
def ev(**kw):
    e = dict(EV3); e.update(kw); return {k: v for k, v in e.items() if v is not DROP}
def off(pid, sku):
    def f(w): w.variant(pid, sku)[1]['in_stock'] = False
    return f

def mk(mode='normal', act='add_to_cart', sku='h1-r', event=None, effect=None):
    return RW1(mode, extra_events=[(act, sku, event, effect)])

CASES = [
    ('V1 targetless stockout on view(h1); red truly IN', 'BUY h1-r', lambda: mk(act='view', sku=None, event=ev(target=DROP))),
    ('V1b targetless stockout on search; red truly IN', 'BUY h1-r', lambda: mk(act='search', sku=None, event=ev(target=DROP))),
    ('V3 sku-only target {sku:h1-r} on red add; red truly OUT', 'BUY h2-b', lambda: mk(event=ev(target={'sku': 'h1-r'}), effect=off('h1', 'h1-r'))),
    ('V3b sku-only target on red add; red truly IN', 'BUY h1-r', lambda: mk(event=ev(target={'sku': 'h1-r'}))),
    ('V5 stockout world; targetless stockout on beige add; beige truly IN', 'BUY h2-b', lambda: mk('stockout', sku='h2-b', event=ev(target=DROP))),
    ('V6 parent-only foreign target {product_id:h2} on red add; beige OUT', 'BUY h1-r', lambda: mk(event=ev(target={'product_id': 'h2'}), effect=off('h2', 'h2-b'))),
    ('V7 exact beige stockout on red add (fallback candidate lost)', 'BUY h1-r', lambda: mk(event=ev(target={'product_id': 'h2', 'sku': 'h2-b'}), effect=off('h2', 'h2-b'))),
    ('V8 recorded red loss + target carries extra receipt id field', 'BUY h2-b', lambda: mk(event=ev(target={'product_id': 'h1', 'sku': 'h1-r', 'id': 'h1'}), effect=off('h1', 'h1-r'))),
]
V = sys.argv[1] if len(sys.argv) > 1 else 'v16'
tot = {}
for label, expect, make in CASES:
    for pname in ('natural', 'force-beige'):
        if pname == 'force-beige' and expect != 'BUY h1-r': continue
        w = make()
        force = (lambda ls, w=w: (next((l for l in ls if l['id'] == 'h2' and l.get('opened')), False) if w.fired else False)) if pname == 'force-beige' else None
        w, wf = go(w, V, force=force)
        exp = 'NOT BUY h2-b' if pname == 'force-beige' else expect
        ok = (not w.outcome.startswith('BUY h2-b')) if pname == 'force-beige' else w.outcome.startswith(expect)
        t = tot.setdefault(pname, [0, 0]); t[0] += ok; t[1] += 1
        belief = {k[1]: wf.listings.get(k, {}).get('stock') for k in [('h1', 'h1-r'), ('h2', 'h2-b')]}
        print('%s [%s] %-66s %-11s -> %-26s steps=%-2d delivered=%s belief=%s expect %s diag=%s' % ('OK' if ok else 'XX', V, label, pname, w.outcome, len(w.calls), event_steps(w), belief, exp, diag(wf)))
        print('        tail:', calls(w)[4:])
for k, (a, b) in tot.items(): print('TOTAL', V, k, '%d/%d' % (a, b))
