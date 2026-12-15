"""Probe B' in both frozen forks. Run from private/oro with python3 -I -B.

All candidate products are unchanged, in-stock catalogue records. The request,
parsed need, initial bowl and store are controlled. The only model reply is {}.
These cases measure checkout given a reading, with no inference about how often
the model writes the reading or how a live validator would score the order.
"""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

FORK = Path('forks/fork_3')
FIXTURE = FORK / 'analysis/v4-build/guard_fixtures_v4.py'
with gzip.open('notes/qualifying-replica/data/catalogue.jsonl.gz', 'rt') as source:
    products = {p['id']: p for row in map(json.loads, source)
                if (p := row.get('detail')) and p.get('stock_ok')}


def load(version, digest):
    path = FORK / (f'agent_{version}.py' if version != 'v6' else 'agent.py')
    assert sha256(path.read_bytes()).hexdigest() == digest
    sys.argv = [str(FIXTURE), str(path)]
    return runpy.run_path(str(FIXTURE), run_name='fixture')


arms = {
    'v4': load('v4', 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed'),
    'v5': load('v5', 'e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5'),
    'v6': load('v6', '82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a'),
}
pair = ['p-361d8da5721d', 'p-69b1d52e8e6e']
shirts = ['p-b86b57ef2921', 'p-4293f8ccc248']
groups = {kind: sorted(i for i, d in products.items()
                       if d['aisle_name'] == 'Cola' and d['facts'].get('pack type') == kind)
          for kind in ['multipack', '6-pack', 'single']}
assert len(groups['6-pack']) == 3 and products[pair[0]]['facts']['pack size'] == '6 pieces'
assert all(products[i]['facts']['pack size'] in ('6', '6 pieces') for i in groups['6-pack'])


def checkout(f, request, need, ids, held):
    m, ep = f['m'], f['basket']()
    aisle = products[ids[0]]['aisle_name']
    ep.request = 'Buy ' + ('one red bowl and ' if held else '') + request + '. Decline if unavailable.'
    ep.items = ep.items[:int(held)] + [m.Item(aisle, aisle, 1, [need])]
    ep.rows = {i: products[i] for i in ids}
    if held:
        ep.rows['B100'] = dict(id='B100', aisle_name='bowl', price=10, stock_ok=True,
                               facts=dict(color='red', size='large'))
    ep.full, ep.seen_order = ep.rows.copy(), list(ep.rows)
    ep.price_key, ep.stock_key, ep.id_key = 'price', 'stock_ok', 'id'
    ep.cart_lines = {'B100': 1} if held else {}
    cart, ordered = ep.cart_lines.copy(), []

    def write(args):
        cart[args['sku']] = args['qty']
        return dict(lines=[dict(sku=i, qty=q) for i, q in cart.items() if q]), False

    def buy(args):
        ordered.extend(i for i, q in cart.items() if q)
        return {'worked': True}, True

    router = f['Router'](store={'set_qty': write, 'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    number = len(ep.items)
    fit = [[ep.states_needs(i, number), m._v16_fit(ep, i, number)] for i in ids]
    ep.finish(again=False)
    assert ep.finished and router.actions[-1] in ('order', 'decline')
    return dict(states_and_fit=fit, actions=router.actions, ordered=ordered)


for i in pair + groups['6-pack'] + shirts:
    d = products[i]
    facts = {k: d['facts'][k] for k in ('pack type', 'pack size', 'sleeve length') if k in d['facts']}
    print(json.dumps(dict(id=i, aisle=d['aisle_name'], price=d['price'], facts=facts)))

cola = 'a cola, excluding multipacks of any size'
shirt = 'a shirt, excluding short-sleeved shirts'
for value in ('not a multipack', 'excluding multipacks', 'excluding multi-packs'):
    m = arms['v5']['m']
    need = 'pack type: ' + value
    counts = {kind: [sum(m._shuns_ok(m._fact_block(products[i]), need) is True for i in ids), len(ids)]
              for kind, ids in groups.items()}
    print(json.dumps(dict(need=need, v5_accepted_and_total_by_literal_pack_type=counts)))

for request, need, ids in [
    (cola, 'pack type: not a multipack', pair),
    (cola, 'pack type: excluding multipacks', pair),
    (cola, 'pack type: excluding multi-packs', pair),
    (cola, 'pack type: not a multipack', groups['6-pack']),
    (cola, 'pack type: excluding multipacks', groups['6-pack']),
    (shirt, 'sleeve length: not short', shirts),
    (shirt, 'sleeve length: excluding short sleeved', shirts),
]:
    for held in (False, True):
        row = dict(cart='partial' if held else 'empty', request=request, need=need, candidates=ids)
        for version, fixture in arms.items():
            row[version] = checkout(fixture, request, need, ids, held)
        print(json.dumps(row))
