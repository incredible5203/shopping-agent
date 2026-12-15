"""The self-test of the replica variants `unit_counts` and `several_lines` (fork_3's request, section 3). Offline.

Items, as the request lists them:
  1. the default path, with neither variant: no unit clause, the single-line cart tool;
  2. `unit_counts` alone, with the single-line tool: the goal text; an exact count judged as the listing; a short and an
     excess count `request_not_met`; every drawn count capped so a correct listing fits the budget at its line total;
  3. `several_lines` alone (one unit each): replace semantics, an earlier line dropped, an empty list empties the cart;
  4. each answer form under `wrapped_observations` and `text_records` (both in `race48_contract`);
  5. a repeated id keeps its last row;
  6. an unknown id refused whole, the cart unchanged;
  7. both together: a basket whose goals ask different counts, written in both orders, the same verdict;
  8. with `checkout_events`: a refused first checkout, then a rewrite of the whole cart, then the order;
  9. draws fixed per basket, goal and seed; their shares over the 30 tasks' baskets and seeds 0-3 are reported.

usage: python3 -I -B variant_check_lines.py
"""
import collections
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
import r20_replica_world as RW  # noqa: E402
from replica_basket import ReplicaBasket, _row  # noqa: E402

checks = []


def check(name, ok, detail=''):
    checks.append(ok)
    print('ok ' if ok else 'BAD', name, ('| ' + str(detail)[:220]) if detail and not ok else '')


STORE = RW.Store.get()
TASKS = sorted(STORE.tasks)


def correct_listing(task, units):
    labels = STORE.tasks[task].get('labels') or {}
    budget = (labels.get('rules') or {}).get('budget')
    ids = [json.loads(k)[0][0] for k, lab in (labels.get('orders') or {}).items() if lab.get('category') == 'correct' and len(json.loads(k)) == 1]
    fits = [i for i in ids if not isinstance(budget, (int, float)) or (_row(STORE, i).get('price') or 0) * units <= budget]
    return fits[0] if fits else None


def unwrap(obs):
    while isinstance(obs, dict) and len(obs) == 1 and isinstance(next(iter(obs.values())), dict):
        obs = next(iter(obs.values()))
    return obs


def write(b, lines):
    name, rows_key, id_key, count_key = RW.SEVERAL_LINE_TOOLS[b.contract_style]
    return b.contract_call(name, {rows_key: [{id_key: i, count_key: n} for i, n in lines]})


def checkout(b):
    if b.contract_style:
        finish = RW.RACE48_STYLES[b.contract_style].get('submit_purchase') or RW.RACE48_STYLES[b.contract_style].get('finish')
        name = finish[0]
        return b.contract_call(name, {'KindType': 'commit'} if name == 'ConcludeTask' else {})
    return b.call('submit_purchase', {})


def basket_with(units_wanted, variants, seeds='0123'):
    """The first basket of four consecutive tasks (and a seed) whose drawn counts include every count in units_wanted."""
    for seed in seeds:
        os.environ['REPLICA_SHOPPER_SEED'] = seed
        for start in range(0, len(TASKS) - 3):
            tasks = TASKS[start:start + 4]
            b = ReplicaBasket(tasks, variants=variants)
            if set(units_wanted) <= set(b.unit_counts) and all(correct_listing(t, n) for t, n in zip(tasks, b.unit_counts)):
                return b, tasks, seed
    return None, None, None


# 1. default
os.environ['REPLICA_SHOPPER_SEED'] = '0'
b = ReplicaBasket(TASKS[:4], variants=('race48_contract',))
set_tool = next(t for t in b.tools if t['function']['name'] == RW.RACE48_STYLES[b.contract_style]['put_quantity'][0])
check('1 default: no unit clause in the request, the single-line cart tool',
      'of them.' not in b.query and 'array' not in json.dumps(set_tool) and not hasattr(b, 'unit_counts'), (b.query[:200], set_tool))

# 2. unit_counts alone (canonical single-line tool)
b, tasks, seed = basket_with((2,), ('race48_contract', 'unit_counts'))
check('2 a basket with a goal of 2 units exists', b is not None)
if b:
    k2 = b.unit_counts.index(2)
    check('2 the goal text says it', 'I need 2 of them.' in b.query, b.query[:300])

    def judge_with(counts):
        os.environ['REPLICA_SHOPPER_SEED'] = seed
        w = ReplicaBasket(tasks, variants=('race48_contract', 'unit_counts'))
        for t, n, asked in zip(tasks, counts, b.unit_counts):   # the listing fit for the units asked, at the count given
            w.call('put_quantity', {'article': correct_listing(t, asked), 'count_needed': n, 'verb_type': 'plus'})
        w.call('submit_purchase', {})
        return w.basket_verdict()
    exact = judge_with(b.unit_counts)
    short = judge_with([n - 1 if i == k2 else n for i, n in enumerate(b.unit_counts)])
    excess = judge_with([n + 1 if i == k2 else n for i, n in enumerate(b.unit_counts)])
    check('2 exact counts: each part judged as its listing (no unit fault)', all('unit_fault' not in p for p in exact['parts']), exact['parts'])
    check('2 a short count on the 2-unit goal: request_not_met', short['parts'][k2]['category'] == 'request_not_met' and 'unit_fault' in short['parts'][k2], short['parts'][k2])
    check('2 an excess count on it: request_not_met', excess['parts'][k2]['category'] == 'request_not_met' and 'unit_fault' in excess['parts'][k2], excess['parts'][k2])

# 3. several_lines alone
os.environ['REPLICA_SHOPPER_SEED'] = '0'
b = ReplicaBasket(TASKS[:4], variants=('race48_contract', 'several_lines'))
a1, a2 = correct_listing(TASKS[0], 1), correct_listing(TASKS[1], 1)
write(b, [(a1, 1), (a2, 1)])
first = {r['id']: r['qty'] for r in b.trolley}
write(b, [(a2, 1)])
second = {r['id']: r['qty'] for r in b.trolley}
write(b, [])
third = {r['id']: r['qty'] for r in b.trolley if r['qty']}
check('3 the list replaces the cart: an earlier line dropped', first == {a1: 1, a2: 1} and second == {a2: 1}, (first, second))
check('3 an empty list empties the cart', third == {}, third)
set_tool = next(t for t in b.tools if t['function']['name'] == RW.SEVERAL_LINE_TOOLS[b.contract_style][0])
check('3 the cart tool takes a list of lines', 'array' in json.dumps(set_tool), set_tool)

# 4. answer forms
saved = RW.SEVERAL_LINE_FORMS
keys = {'counts': {'amount_due_cost', 'selection_items'}, 'price_first': {'cart_running_total', 'contents_lines'}, 'flag': {'was_applied'}}
for form in ('counts', 'price_first', 'flag'):
    RW.SEVERAL_LINE_FORMS = ((form, 1),)
    try:
        b = ReplicaBasket(TASKS[:4], variants=('race48_contract', 'several_lines'))
        seen = [unwrap(write(b, [(a1, 2)])) for _ in range(4)]
    finally:
        RW.SEVERAL_LINE_FORMS = saved
    ok = all(isinstance(s, dict) and set(s) == keys[form] for s in seen)
    if form == 'price_first':
        ok = ok and all(list(s['contents_lines'][0])[:3] == ['item_amount', 'item_product_id', 'line_count'] for s in seen)
    check(f'4 the answer form "{form}" under wrapped_observations and text_records', ok, seen[:2])

# 5, 6
b = ReplicaBasket(TASKS[:4], variants=('race48_contract', 'several_lines'))
write(b, [(a1, 1), (a1, 3)])
check('5 a repeated id keeps its last row', {r['id']: r['qty'] for r in b.trolley if r['qty']} == {a1: 3}, b.trolley)
before = [dict(r) for r in b.trolley]
reply = unwrap(write(b, [(a2, 1), ('p-000000000000', 1)]))
check('6 an unknown id: refused whole with a race failure answer, the cart unchanged',
      b.trolley == before and reply in [dict(v) for v in RW.SEVERAL_LINE_FAILURES.values()], (reply, b.trolley))

# 7. both together, both orders
b, tasks, seed = basket_with((1, 2), ('race48_contract', 'unit_counts', 'several_lines'))
check('7 a basket with goals of different counts exists', b is not None)
if b:
    lines = [(correct_listing(t, n), n) for t, n in zip(tasks, b.unit_counts)]
    verdicts = []
    for order in (sorted(lines, key=lambda x: -x[1]), sorted(lines, key=lambda x: x[1])):
        os.environ['REPLICA_SHOPPER_SEED'] = seed
        w = ReplicaBasket(tasks, variants=('race48_contract', 'unit_counts', 'several_lines'))
        write(w, order)
        checkout(w)
        v = w.basket_verdict()
        verdicts.append([(p.get('category'), p.get('units'), p.get('units_asked')) for p in v['parts']])
    check(f'7 counts {b.unit_counts}: larger first and larger last give the same verdict, every count exact',
          verdicts[0] == verdicts[1] and all(u == a for _, u, a in verdicts[0]), verdicts)

# 8. with checkout_events
os.environ['REPLICA_SHOPPER_SEED'] = '0'
b = ReplicaBasket(TASKS[:4], variants=('race48_contract', 'several_lines', 'checkout_events'))
write(b, [(a1, 1)])
first = checkout(b)
write(b, [(a2, 1)])
second = checkout(b)
check('8 checkout_events: the first checkout refused, the cart rewritten, then ordered',
      'refusal' in json.dumps(first) and b.orders and {l['id'] for l in b.orders[-1]['lines']} == {a2}, (first, b.orders))

# 9. draws
counts, forms, same = collections.Counter(), collections.Counter(), True
for seed in '0123':
    os.environ['REPLICA_SHOPPER_SEED'] = seed
    for start in range(0, len(TASKS), 6):
        tasks = TASKS[start:start + 6]
        x = ReplicaBasket(tasks, variants=('race48_contract', 'unit_counts', 'several_lines'))
        y = ReplicaBasket(tasks, variants=('race48_contract', 'unit_counts', 'several_lines'))
        same &= x.unit_counts == y.unit_counts and x.several_lines_form() == y.several_lines_form()
        counts.update(x.unit_counts)
        forms[x.several_lines_form()] += 1
        same &= all(correct_listing(t, n) for t, n in zip(tasks, x.unit_counts) if correct_listing(t, 1))   # 3 tasks have no correct label
check('9 draws fixed per basket, goal and seed; every drawn count of a goal with a correct listing has one within the budget', same)
total = sum(counts.values())
print('   unit counts over the six-goal baskets of the 30 tasks, seeds 0-3 (after the cap):', {k: f'{v} ({v / total:.0%})' for k, v in sorted(counts.items())},
      '| answer forms by basket:', dict(forms))
print(f'passed {sum(checks)} of {len(checks)}')
sys.exit(0 if all(checks) else 1)
