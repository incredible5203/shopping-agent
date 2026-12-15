"""I10's check 4 (the notice, section 1): the replica variant `checkout_events` does what its text says.

Offline; no agent runs. Through the replica's own canonical calls (put_quantity, submit_purchase) on one-item worlds
and a basket, it checks:
  1. without the variant the first checkout is accepted (the default path);
  2. with it the first checkout is refused in the races' shape ({"observation": {...}, "refusal": [text]}), nothing is
     ordered, and a second checkout is accepted;
  3. each ground's effect and verdict (the ground forced): stock (an order holding the line: request_not_met),
     budget down (a limit of four fifths; an order above it: request_not_met), budget up (no fault), price (the cart
     line's price up a fifth), drop (the text names a requirement; the verdict is the one without the event);
  4. under race48_contract the refusal survives the contract's success flag and the wrapper;
  5. a basket: the refusal, then the order; a stock event marks the goal holding the line, a new limit the basket;
  6. the draw is fixed per task and seed, and its grounds over every task and seeds 0-3 are reported.

usage: python3 -I -B variant_check.py      (repository root or anywhere)
"""
import collections
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
import r20_replica_world as RW  # noqa: E402
from replica_basket import ReplicaBasket  # noqa: E402

TASK, LINE = 't-0040fbe66b', 'p-65fd1b4e012b'
checks = []


def check(name, ok, detail=''):
    checks.append(ok)
    print('ok ' if ok else 'BAD', name, ('| ' + str(detail)[:160]) if detail and not ok else '')


def world(variants, task=TASK):
    os.environ['REPLICA_SHOPPER_SEED'] = '0'
    w = RW.ReplicaWorld(task, search='observed', variants=variants)
    w.call('put_quantity', {'article': LINE, 'count_needed': 1, 'verb_type': 'plus'})
    return w


def forced(ground, variants=('checkout_events',)):
    saved = RW.CHECKOUT_GROUNDS
    RW.CHECKOUT_GROUNDS = ((ground, 1),)
    try:
        w = world(variants)
        first = w.call('submit_purchase', {})
        second = w.call('submit_purchase', {})
    finally:
        RW.CHECKOUT_GROUNDS = saved
    return w, first, second


# 1, 2
w = world(())
r = w.call('submit_purchase', {})
check('1 without the variant the first checkout is accepted', 'refusal' not in r and len(w.orders) == 1, r)
plain_verdict = RW.judge(w).category
w = world(('checkout_events',))
r = w.call('submit_purchase', {})
check('2 the first checkout is refused in the races\' shape', set(r) == {'observation', 'refusal'} and r['observation'] == {'fine': True}
      and isinstance(r['refusal'], list) and r['refusal'] and not w.orders and not w.finished, r)
r2 = w.call('submit_purchase', {})
check('2 a second checkout is accepted', 'refusal' not in r2 and len(w.orders) == 1 and w.finished, r2)

# 3
w, _, _ = forced('stock')
v = RW.judge(w)
check('3 stock: an order holding the sold-out line is request_not_met', v.category == 'request_not_met' and v.basis == 'checkout_event', (v.category, v.details))
w, first, _ = forced('budget down')
price = next(row['price'] for row in w.trolley if row['id'] == LINE)
v = RW.judge(w)
check('3 budget down: a limit of four fifths, named in the text; the same cart is over it',
      w.checkout_event['limit'] == int(price * 4 / 5) and str(w.checkout_event['limit']) in first['refusal'][0]
      and v.category == 'request_not_met', (w.checkout_event, v.category))
w, first, _ = forced('budget up')
check('3 budget up: more room, no fault', RW.judge(w).category == plain_verdict and w.checkout_event['limit'] > price, w.checkout_event)
w, _, _ = forced('price')
check('3 price: the cart line costs a fifth more', w.checkout_event['new_price'] == round(w.checkout_event['old_price'] * 6 / 5)
      and next(row['price'] for row in w.trolley if row['id'] == LINE) == w.checkout_event['new_price'], w.checkout_event)
w, first, _ = forced('drop')
check('3 drop: the text names a requirement, the verdict is unchanged',
      (w.checkout_event['field'] or 'that last condition') in first['refusal'][0] and RW.judge(w).category == plain_verdict,
      (w.checkout_event, first['refusal'], RW.judge(w).category, plain_verdict))

# 4
w = world(('race48_contract', 'checkout_events'))
shown = w.present('submit_purchase', {'observation': {'fine': True}, 'refusal': ['x']})
style = RW.RACE48_STYLES[w.contract_style]
check('4 race48_contract: the refusal stays beside the contract\'s success flag', shown == {'observation': dict(style['finish_ok']), 'refusal': ['x']}, shown)
wrapped = [w.wrap({'observation': {'fine': True}, 'refusal': ['x']}) for _ in range(1)]
check('4 the wrapper leaves the refusal at the top', all(set(o) == {'observation', 'refusal'} and o['refusal'] == ['x'] for o in wrapped), wrapped)
check('4 the plain contract result is unchanged', w.present('submit_purchase', {'fine': True}) == dict(style['finish_ok']))

# 5
tasks = ['t-0040fbe66b', 't-108fbf1075', 't-20fcb00ff0', 't-275498f5da']
saved = RW.CHECKOUT_GROUNDS
for ground in ('stock', 'budget down'):
    RW.CHECKOUT_GROUNDS = ((ground, 1),)
    try:
        os.environ['REPLICA_SHOPPER_SEED'] = '0'
        b = ReplicaBasket(tasks, variants=('checkout_events',))
        picks = []
        for t in tasks:
            key = next(iter(b.store.tasks[t]['labels']['orders']))
            line = RW.json.loads(key)[0][0]
            picks.append(line)
            b.call('put_quantity', {'article': line, 'count_needed': 1, 'verb_type': 'plus'})
        first = b.call('submit_purchase', {})
        b.call('submit_purchase', {})
        out = b.basket_verdict()
    finally:
        RW.CHECKOUT_GROUNDS = saved
    if ground == 'stock':
        marked = [p for p in out['parts'] if p.get('checkout_event')]
        check('5 basket, stock: refused, then ordered; the goal holding the line is request_not_met',
              'refusal' in first and out['ordered'] and len(marked) == 1 and marked[0]['category'] == 'request_not_met'
              and not out['complete'], (first, out.get('parts')))
    else:
        check('5 basket, budget down: the new limit is read on the whole order', bool(out.get('checkout_event_fault')) and not out['complete'],
              out.get('checkout_event_fault'))

# 6
draws = collections.Counter()
same = True
store = RW.Store.get()
for seed in '0123':
    os.environ['REPLICA_SHOPPER_SEED'] = seed
    for t in store.tasks:
        w = RW.ReplicaWorld(t, search='observed', variants=('checkout_events',))
        lines = [{'id': LINE, 'price': 1000, 'qty': 1}]
        e1, e2 = w.draw_checkout_event([dict(x) for x in lines]), w.draw_checkout_event([dict(x) for x in lines])
        same &= e1['ground'] == e2['ground'] and e1['text'] == e2['text']
        draws[e1['ground']] += 1
check('6 the draw is fixed per task and seed', same)
total = sum(draws.values())
print('   grounds over every task and seeds 0-3:', {g: f'{n} ({n / total:.0%})' for g, n in draws.most_common()},
      '| R3 shares:', {g: f'{n / sum(c for _, c in RW.CHECKOUT_GROUNDS):.0%}' for g, n in RW.CHECKOUT_GROUNDS})
print(f'passed {sum(checks)} of {len(checks)}')
sys.exit(0 if all(checks) else 1)
