"""Offline v3/v4 comparisons for exclusion evidence at checkout.

Run from private/oro with the v3 file from 9b48e488a as the first argument.
The v4 fixture supplies the fake store router and empty model replies. The
Sweatshirts and Hoodies aisle records come from the replica catalogue. All requests, extracted
requirements and other records are synthetic. These are behavioral probes.
"""
from hashlib import sha256
from pathlib import Path
import gzip
import json
import runpy
import sys

FORK = Path('forks/fork_3')
VERSIONS = {
    'v3': (Path(sys.argv[1]), '58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d'),
    'v4': (FORK / 'agent_v4.py', 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed'),
}
COTTON, POLYESTER, UNKNOWN = 'p-00e335b6b128', 'p-40effdb9a04b', 'p-30cb3480e554'
catalogue = {}
with gzip.open('notes/qualifying-replica/data/catalogue.jsonl.gz', 'rt') as source:
    for row in source:
        detail = json.loads(row).get('detail') or {}
        if detail.get('id') in (COTTON, POLYESTER, UNKNOWN):
            catalogue[detail['id']] = detail
assert [catalogue[i]['facts']['material'] for i in (COTTON, POLYESTER, UNKNOWN)] == [
    '100% organic cotton', '100% polyester', 'Not specified']


def load(path, digest):
    assert sha256(path.read_bytes()).hexdigest() == digest
    sys.argv = ['guard_fixtures_v4.py', str(path)]
    return runpy.run_path(str(FORK / 'analysis/v4-build/guard_fixtures_v4.py'), run_name='fixture')


def run(lib, held, category, request, need, records):
    m = lib['m']
    ep = lib['basket']()
    ep.request = 'Buy ' + ('one red bowl and ' if held else '') + request + '. Decline if unavailable.'
    ep.items = ep.items[:int(held)] + [m.Item(category, records[0]['aisle_name'], 1, [need])]
    ep.rows = {r['id']: r for r in records}
    if held:
        ep.rows['B100'] = dict(id='B100', aisle_name='bowl', price=10, stock_ok=True,
                               facts=dict(color='red', size='large'))
    ep.full = ep.rows.copy()
    ep.seen_order = list(ep.rows)
    ep.price_key, ep.stock_key, ep.id_key = 'price', 'stock_ok', 'id'
    ep.cart_lines = {'B100': 1} if held else {}
    cart = dict(ep.cart_lines)
    purchased = []

    def write(args):
        cart[args['sku']] = args['qty']
        return dict(lines=[dict(sku=i, qty=q) for i, q in cart.items() if q]), False

    def buy(args):
        purchased.extend(i for i, q in cart.items() if q)
        return {'worked': True}, True

    router = lib['Router'](store={'set_qty': write, 'order': buy, 'decline': ({}, True)})
    lib['proxy'].ProxyClient.post_verbose = router
    number = len(ep.items)
    evidence = {r['id']: [ep.states_needs(r['id'], number), m._v16_fit(ep, r['id'], number)]
                for r in records}
    ep.finish(again=False)
    assert ep.finished and router.actions[-1] in ('order', 'decline')
    return {'state_and_fit': evidence, 'calls': router.actions, 'ordered': purchased}


def cable(field, value):
    return [dict(id='C200', aisle_name='cable', price=11, stock_ok=True,
                 facts={'color': 'black', field: value})]


pair = [catalogue[COTTON], catalogue[POLYESTER]]
cases = [
    ('single', 'Sweatshirts and Hoodies', 'an item from the Sweatshirts and Hoodies aisle without cotton', 'material: not cotton', pair),
    ('alternative', 'Sweatshirts and Hoodies', 'an item from the Sweatshirts and Hoodies aisle containing neither cotton nor wool',
     'material: not cotton or wool', pair),
    ('unstated', 'Sweatshirts and Hoodies', 'an item from the Sweatshirts and Hoodies aisle without cotton', 'material: not cotton',
     pair + [catalogue[UNKNOWN]]),
    ('excluding', 'Sweatshirts and Hoodies', 'an item from the Sweatshirts and Hoodies aisle without cotton', 'material: excluding cotton', pair),
    ('known cap', 'cable', 'a cable no more than 200 cm long', 'length: no more than 200 cm',
     cable('length', '250 cm')),
    ('same cap', 'cable', 'a cable with length not to exceed 200 cm', 'length: not to exceed 200 cm',
     cable('length', '250 cm')),
    ('spaced', 'cable', 'a cable without a 2 pin plug', 'plug type: not 2 pin', cable('plug type', '2 pin')),
    ('joined', 'cable', 'a cable without a 2 pin plug', 'plug type: not 2 pin', cable('plug type', '2pin')),
]
print(json.dumps({'material_and_price': {i: [d['facts']['material'], d['price']] for i, d in catalogue.items()}}))
agents = {v: load(*args) for v, args in VERSIONS.items()}
for name, category, request, need, records in cases:
    for held in (True, False):
        item = {'case': name, 'cart': 'partial' if held else 'empty', 'need': need}
        for v, lib in agents.items():
            item[v] = run(lib, held, category, request, need, records)
        print(json.dumps(item))
