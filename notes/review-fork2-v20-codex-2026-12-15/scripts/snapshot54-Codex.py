"""Cross-check race 54's replay carts against the last public store view.

From private/oro run
    python3 -I -B snapshot54-Codex.py forks/fork_2 REPLAY_DIR

Use only a nonempty snapshot after the last edit and before a successful checkout.
Verify quantity and price using the store's reported total. No agent is loaded.
"""
import collections
import json
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'analysis' / 'e2-judge' / 'replay'))
import engine51 as E

schema = {
    'buy_selection': ('set_to_cart', 'my_items', 'current_selection', 'product_id', 'number', 'amount', 'amount_due_cost'),
    'orderBuy': ('itemAdd', 'summaryBag', 'bag_items', 'id', 'amount_held', 'unit_charge', 'cart_total'),
    'CheckoutItem': ('HoldToBasket', 'BagList', 'contents', 'key', 'units', 'unit_list_price', 'cart_cart_total'),
}
with (Path(sys.argv[2]) / 'eps54.pkl').open('rb') as f:
    bodies = [e['body'] for e in pickle.load(f) if e['body']]
E.learn_roles(bodies)
groups = collections.defaultdict(collections.Counter)
for b in bodies:
    if b['termination_code'] != 'placed_order':
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None:
        continue
    buy = calls[k]['tool']
    edit, view, items, key, qty, price, total = schema[buy]
    last = next((c for c in reversed(calls[:k]) if c['tool'] in (edit, view)), None)
    if not last or last['tool'] != view:
        continue
    snapshot = E.unwrap(last['obs'])
    lines = snapshot.get(items) or []
    if not lines or sum(i[qty] * i[price] for i in lines) != snapshot[total]:
        continue
    actual = {i[key]: i[qty] for i in lines}
    replay = E.cart_at(calls, k)
    groups[buy].update(verified=1, mismatch=int(actual != replay),
                       different_ids=int(set(actual) != set(replay)),
                       passed=int(b['passed']), passed_mismatch=int(b['passed'] and actual != replay),
                       actual_over_50=int(sum(actual.values()) > 50), replay_over_50=int(sum(replay.values()) > 50))
for name, data in sorted(groups.items()):
    print(name, json.dumps(dict(data), sort_keys=True))
