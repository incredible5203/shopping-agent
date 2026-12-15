"""Kevin's v6-plan probes (notes/review-fork3-v6-plan-codex-2026-12-15/probes-Codex.py) run on the v6 candidate: the same cases,
loading the v5-review probe copies that end with the candidate (probes/*-Codex-on-v6.py). Run from private/oro."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import runpy
import sys

prior = Path('forks/fork_3/analysis/v7-build/probes')


def load(name):
    old = sys.argv
    try:
        with redirect_stdout(StringIO()):
            return runpy.run_path(str(prior / f'{name}-Codex-on-v6.py'))
    finally:
        sys.argv = old


# Reuse the native proxy and scripted gate verbatim. It sets a hold only on "No".
a = load('approval')
f = a['fixture']
assert a['version'] == 'v6'


# Seed exactly the state C1 would have after recording the actual count.
# Keep an independent store. Any attempt to repair is rejected.
def recorded_count(have):
    s = f['basket']()
    s.request = 'Buy a red bowl and two blue cups. If unavailable, end without buying.'
    s.items[1].qty = 2
    s.cart_lines['C200'] = have
    actual, bought = s.cart_lines.copy(), []

    def buy(args):
        bought.append(actual.copy())
        return {'accepted': True}, True

    router = f['Router'](store={'set_qty': ({'failure_message': 'LIMIT'}, False),
                                 'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    fixes = s.count_fixes()
    s.finish(again=False)
    return dict(count_fixes=fixes, actions=router.actions, bought=bought)


for count in (1, 2, 3):
    print('Target two cups, held', count, json.dumps(recorded_count(count), sort_keys=True))

for field in ('stock', 'requested'):
    row = {'id': 'C200', 'qty': 1, field: 2}
    old = f['basket']().cart_took('set_qty', {'sku': 'C200', 'qty': 2}, row)
    print('Target two cups', row, 'v6 taken', old)

for key in ('YES', 'NO', 'PENDING'):
    result = a['run'](f, [a[key]], False)
    print('First reply', key, json.dumps(result, sort_keys=True))


# A gate tool can write the cart. Test a read-only control and a quantity change.
def in_gate(change):
    s = f['basket']([dict(when='order', step='Obtain my explicit approval before ordering', messages=1)])
    s.cart_lines['C200'] = 1
    s.request = 'Buy one red bowl and one blue cup. Ask for my explicit approval before ordering.'
    s.tools.append(f['tool']('stock', sku=dict(type='string')))
    s.schemas['stock'] = s.tools[-1]['function']['parameters']
    actual = s.cart_lines.copy()
    approved, bought, turns = [], [], []

    def ask(args):
        approved.append(actual.copy())
        return {'reply': 'Yes, proceed.'}, False

    def write(args):
        actual[args['sku']] = args['qty']
        return {'lines': [{'sku': k, 'qty': q} for k, q in actual.items()]}, False

    def buy(args):
        bought.append(actual.copy())
        return {'accepted': True}, True

    def model(body):
        if f['m']._spend_kind(body['messages']) != 'gate':
            return '{}'
        turns.append(1)
        call = None
        if len(turns) == 1:
            call = dict(tool='ask', args=dict(words='May I order this basket?'))
        if len(turns) == 2:
            call = dict(tool='set_qty', args=dict(sku='C200', qty=2)) if change else dict(tool='stock', args=dict(sku='C200'))
        return json.dumps(dict(steps=[dict(step=s.process[0]['step'], done=bool(approved), lines=[1] if approved else [])], call=call))

    router = f['Router'](models=model, store={'ask': ask, 'stock': ({'available': True}, False),
                                             'set_qty': write, 'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    s.finish(again=False)
    return dict(actions=router.actions, approved=approved, recorded=s.cart_lines, bought=bought)


for change in (False, True):
    print('Gate mutation', change, json.dumps(in_gate(change), sort_keys=True))


# Contrast a verified exclusion already in the cart with an already-held single.
e = load('exclusions')
f = e['arms']['v6']
products = e['products']
need = 'pack type: excluding multipacks'
singles = e['groups']['single']
sizes = {i: products[i]['facts'].get('pack size') for i in singles}
assert len(singles) == 29
print('In-stock Cola singles', len(singles), 'missing size', sum(v is None for v in sizes.values()))
print('All present sizes', sorted((i, v) for i, v in sizes.items() if v))
for held in e['pair']:
    s = f['basket']()
    s.request = 'Buy a cola, excluding multipacks of any size. Decline if unavailable.'
    s.items = [f['m'].Item('Cola', 'Cola', 1, [need])]
    s.rows = {i: products[i] for i in e['pair']}
    s.full, s.seen_order = s.rows.copy(), list(s.rows)
    s.price_key, s.stock_key, s.id_key = 'price', 'stock_ok', 'id'
    s.cart_lines, actual, bought = {held: 1}, {held: 1}, []

    def write(args):
        actual[args['sku']] = args['qty']
        return dict(lines=[dict(sku=i, qty=q) for i, q in actual.items() if q]), False

    def buy(args):
        bought.append({i: q for i, q in actual.items() if q})
        return {'accepted': True}, True

    router = f['Router'](store={'set_qty': write, 'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    matched = s.states_needs(held, 1)
    fit = f['m']._v16_fit(s, held, 1)
    s.finish(again=False)
    print('Held', held, products[held]['facts']['pack type'], 'states_needs', matched, 'fit', fit,
          'actions', router.actions, 'bought', bought)
