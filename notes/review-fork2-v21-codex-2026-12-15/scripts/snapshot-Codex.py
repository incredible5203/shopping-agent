"""Revisit the v20 review's race 54 snapshot check with both replay instruments.
The last view is also tested before incorporating it. Role learning used these
histories, so even this comparison is in-sample. Run from private/oro.
"""
import collections
import gzip
import json
import sys
from pathlib import Path

tools = Path('forks/fork_2/analysis')
sys.path[:0] = [str(tools / 'e2-judge/replay'), str(tools / 'v21-instruments/replay')]
import engine51 as E
import roles_v21 as R

schema = {
    'buy_selection': ('set_to_cart', 'my_items', 'current_selection', 'product_id', 'number', 'amount', 'amount_due_cost'),
    'orderBuy': ('itemAdd', 'summaryBag', 'bag_items', 'id', 'amount_held', 'unit_charge', 'cart_total'),
    'CheckoutItem': ('HoldToBasket', 'BagList', 'contents', 'key', 'units', 'unit_list_price', 'cart_cart_total'),
}

raw = Path('../../local-runs/wesley-2026-12-15/race54/raw/feedback')
bodies = []
for path in sorted(raw.glob('*/*.json.gz')):
    with gzip.open(path) as f:
        bodies.append(json.load(f)['body'])
assert len(bodies) == 4140
E.learn_roles(bodies)
original = {}
for i, b in enumerate(bodies):
    if b['termination_code'] == 'placed_order':
        calls = E.calls_of(b)
        k = E.final_buy(calls)
        if k is not None:
            original[i] = (k, E.cart_at(calls, k))
R.load(E, Path('../../local-runs/anthony-2026-12-15/v21-replay54/roles54.json'))
groups = collections.defaultdict(collections.Counter)
for i, (k, old) in original.items():
    b = bodies[i]
    calls = E.calls_of(b)
    assert E.final_buy(calls) == k
    buy = calls[k]['tool']
    edit, view, items, key, qty, price, total = schema[buy]
    j = next((idx for idx in reversed(range(k)) if calls[idx]['tool'] in (edit, view)), None)
    if j is None or calls[j]['tool'] != view:
        continue
    snapshot = E.unwrap(calls[j]['obs'])
    lines = snapshot.get(items) or []
    if not lines or sum(x[qty] * x[price] for x in lines) != snapshot[total]:
        continue
    actual = {x[key]: x[qty] for x in lines}
    groups[buy].update(verified=1, passed=int(b['passed']), old_mismatch=int(actual != old),
                       before_view_mismatch=int(actual != E.cart_at(calls, j)),
                       new_mismatch=int(actual != E.cart_at(calls, k)))
for name, data in sorted(groups.items()):
    print(name, json.dumps(dict(data), sort_keys=True))
