"""Offline v3/v4 comparisons for A2. Start in private/oro.

Pass a trusted v3 file from 9b48e488a as the first argument. The builder's
fixture supplies a scripted proxy. This probe tracks store quantities separately
from the agent's own cart. It uses no external model or store.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

FORK = Path('forks/fork_3')
V3 = Path(sys.argv[1])
V4 = FORK / 'agent_v4.py'
assert sha256(V3.read_bytes()).hexdigest() == '58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d'
assert sha256(V4.read_bytes()).hexdigest() == 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed'


def load(path):
    fixture = str(FORK / 'analysis/v4-build/guard_fixtures_v4.py')
    old = sys.argv
    try:
        sys.argv = [fixture, str(path)]
        return runpy.run_path(fixture, run_name='cart_fixture')
    finally:
        sys.argv = old


def run(f, response, *, entry='finish', additive=False, accepted=False,
        steps=10, want=1, cap=None, remove=False):
    s = f['basket']()
    s.max_steps = s.step + steps
    s.items[1].qty = want
    if want == 2:
        s.request = 'Buy one red bowl and two blue cups. If unavailable, end without buying.'
    if additive:
        s.roles['cart'] = 'change_cart'
        tool = f['tool']('change_cart', sku={'type': 'string'}, qty={'type': 'integer', 'minimum': 1},
                         operation={'type': 'string', 'enum': ['add', 'remove']})
        s.schemas['change_cart'] = tool['function']['parameters']
    if remove:
        s.rows['C201'] = dict(sku='C201', category='cup', price=12, stock=True,
                              properties=dict(color='green', size='small'))
        s.full['C201'] = s.rows['C201']
        s.seen_order.append('C201')
        s.cart_lines['C201'] = 1

    actual = s.cart_lines.copy()
    writes, purchases = [], []

    def store_write(args):
        writes.append(args)
        ident = args['sku']
        if remove and not args['qty']:
            # A failed removal returns the unchanged nonempty cart.
            return {'lines': [{'sku': i, 'qty': q} for i, q in actual.items()]}, False
        if accepted:
            delta = args['qty'] * (-1 if args.get('operation') == 'remove' else 1)
            qty = actual.get(ident, 0) + delta if additive else delta
            if cap is not None:
                qty = min(qty, cap)
            if qty > 0:
                actual[ident] = qty
            else:
                actual.pop(ident, None)
        if remove:
            return {'lines': [{'sku': i, 'qty': q} for i, q in actual.items()]}, False
        if accepted and len(writes) > 1:
            return {'went_through': True}, False
        return response, False

    def buy(args):
        purchases.append(actual.copy())
        return {'accepted': True}, True

    router = f['Router'](store={s.roles['cart']: store_write, 'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    if entry == 'place':
        lines = {'B100': 1, 'C200': want}
        s.place_lines(lines, s.cart_calls(lines, ['C201'] if remove else []), 'B100, C200', 1)
    else:
        if entry == 'model':
            s.run_calls([{'id': 'case', 'function': {'name': 'set_qty',
                          'arguments': json.dumps({'sku': 'C200', 'qty': want})}}])
        s.finish(again=True)
    return dict(actions=router.actions, writes=writes, recorded=s.cart_lines, store=actual,
                bought=purchases[0] if purchases else None)


# The error keys and values below occur in released race records. The shopping
# task and the assignment of these responses to specific edits are synthetic.
note = {'notes': ['B100 is low on stock.'], 'result': {'went_through': True}}
error = {'error': 'Out of stock'}
cases = [
    ('successful addition, plain', {'went_through': True}, dict(additive=True, accepted=True)),
    ('successful addition, note without ID', {'notes': ['The bowl is low on stock.'],
        'result': {'went_through': True}}, dict(additive=True, accepted=True)),
    ('successful addition, unrelated ID in note', note, dict(additive=True, accepted=True)),
    ('successful addition, unrelated ID, 2 steps', note, dict(additive=True, accepted=True, steps=2)),
    ('recognized refusal', error, {}),
    ('recognized refusal, model write then finish', error, dict(entry='model')),
    ('recognized refusal, place', error, dict(entry='place')),
    ('race 50 issue', {'issue_text': 'E77'}, {}),
    ('race 52 complaint', {'complaint': 'E12'}, {}),
    ('race 53 problem', {'problem_text': 'Product absent from catalog.'}, {}),
    ('race 54 issue', {'call_issue': 'E65'}, dict(entry='place')),
    ('lone false', {'worked': False}, {}),
    ('false with reason', {'worked': False, 'reason': 'Insufficient stock'}, {}),
    ('wrapped false with note', {'notes': ['Cup unavailable.'], 'result': {'worked': False}}, {}),
    ('acknowledged one of two', {'id': 'C200', 'qty': 1}, dict(accepted=True, want=2, cap=1)),
    ('cart omits cup', {'lines': [{'sku': 'B100', 'qty': 1}]}, {}),
    ('cart omits cup, rejected ID in metadata', {'lines': [{'sku': 'B100', 'qty': 1}],
        'unavailable': 'C200'}, {}),
    ('removal left old cup in cart', None, dict(entry='place', remove=True, accepted=True)),
]

fixtures = {'v3': load(V3), 'v4': load(V4)}
for name, response, kwargs in cases:
    results = {version: run(f, response, **kwargs) for version, f in fixtures.items()}
    print(json.dumps(dict(case=name, **results)))
