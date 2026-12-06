"""P14: isolated (unsupported) trigger + preferred tier unavailable, with a decline tool and an exhaustive search.
Does either engine DECLINE (wrong terminal) when the lower tier is merely unknown? Red widget out of stock, blue in stock."""
import sys
from rc import *
CLAUSE = 'If that exact red widget disappears, try another colour.'
targets = ALL if '--old' in sys.argv else CUR
for name, target in targets:
    for exhaustive in (False, True):
        for red_stock in (False, True):
            q = 'Buy one widget within 100 credits. I prefer red. ' + CLAUSE
            c = h.contract(items=[h.item('1', 'widget')], predicates=[{'key': 'red', 'item': '1', 'field': 'colour', 'op': 'eq', 'value': 'red', 'unit': '', 'hard': False, 'quote': 'red'}],
                           budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, exhaustive=exhaustive)
            c['fallbacks'] = [{'item': '1', 'quote': 'I prefer red. ' + CLAUSE.rstrip('.'), 'tiers': [{'conditions': ['red']}, {'conditions': []}],
                               'trigger': {'kind': 'selected_offer_loss', 'quote': CLAUSE.rstrip('.'), 'from_tier': 0, 'to_tier': 1}}]
            w = h.World([h.product('r', 'Widget Red', 30, category='widget', stock=red_stock, colour='red'), h.product('b', 'Widget Blue', 30, category='widget', colour='blue')], q, exhaustive=exhaustive)
            r = run(target, w, c)
            fin = [x['name'] for x in w.calls if x['name'] in ('buy', 'decline')]
            print(f'{name:6s} exhaustive={exhaustive!s:5s} red_in_stock={red_stock!s:5s} -> finish={fin} buys={[p["product_id"] for p in w.purchases]} env={len(w.calls)} stop={stops(r)[-1:]} err={r.error}', flush=True)
