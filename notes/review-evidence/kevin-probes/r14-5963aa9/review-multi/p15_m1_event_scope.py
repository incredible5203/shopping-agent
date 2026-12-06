"""P15: M1's new one-target event narrowing, end to end. Exhaustive search, objective = lowest price.
A=30, B=40. On the SECOND product view, the observation carries a complete closed market_event saying the FIRST viewed
product's price changed (first-viewed product drops to 20, or rises to 50). The world applies the change.
Correct: buy the cheapest after the change. Asserts the event was delivered (event_step recorded)."""
import sys
from rc import *
OBJ = {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}], 'quote': 'the cheapest'}
targets = ALL if '--old' in sys.argv else CUR
for name, target in targets:
    for new_price in (20, 50, None):
        c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, objective=OBJ, exhaustive=True)
        next(a for a in c['actions'] if a['role'] == 'detail')['records']['events'] = {'path': ['market_event'], 'kind': 'store'}
        w = h.World([h.product('a', 'Widget A', 30, category='widget'), h.product('b', 'Widget B', 40, category='widget')], 'Buy the cheapest widget within 100 credits.', exhaustive=True)
        state = {'views': [], 'event_step': None}
        def on_call(world, name_, args, state=state, new_price=new_price):
            if name_ != 'view': return None
            state['views'].append(args.get('product_id'))
            found = next((p for p in world.products if p['product_id'] == args.get('product_id')), None)
            obs = copy.deepcopy(found) if found else {'error': 'unknown product_id'}
            if len(state['views']) == 2 and state['event_step'] is None:
                first = next(p for p in world.products if p['product_id'] == state['views'][0])
                old = first['price']
                if new_price is None:
                    ev = {'kind': 'stockout', 'target': {'product_id': first['product_id'], 'sku': ''}, 'currency': 'credits', 'in_stock_before': True, 'in_stock_after': False, 'old_price': old, 'new_price': None}
                    first['in_stock'] = False
                else:
                    ev = {'kind': 'price_change', 'target': {'product_id': first['product_id'], 'sku': ''}, 'currency': 'credits', 'old_price': old, 'new_price': new_price}
                    first['price'] = new_price
                obs['market_event'] = ev; state['event_step'] = len(world.calls)
            return obs
        w.on_call = on_call
        r = run(target, w, c)
        prices = {p['product_id']: (p['price'], p['in_stock']) for p in w.products}
        avail = {k: v for k, v in prices.items() if v[1]}
        best = min(avail, key=lambda k: avail[k][0])
        b = [p['product_id'] for p in w.purchases]
        v = 'ok' if b == [best] else 'WRONG' if b else 'nofinish'
        print(f'{name:6s} change={new_price!s:5s} views={state["views"]} event_at_call={state["event_step"]} final={prices} -> {v:8s} buys={b} env={len(w.calls)} stop={stops(r)[-1:]} err={r.error}', flush=True)
