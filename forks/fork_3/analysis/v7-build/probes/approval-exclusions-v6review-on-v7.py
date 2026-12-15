"""Apply the independent labels through checkout in the v5/v6 local stores.
Run from private/oro with python3 -I -B. Each row is a separately reset shopper.
"""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

fork = Path('forks/fork_3')
fixture = fork / 'analysis/v4-build/guard_fixtures_v4.py'
labels = [json.loads(row) for row in (fork / 'analysis/v6-build/c3_labels/labels.jsonl').read_text().splitlines()]
with gzip.open('notes/qualifying-replica/data/catalogue.jsonl.gz', 'rt') as source:
    products = {p['id']: p for row in map(json.loads, source)
                if (p := row.get('detail')) and p.get('stock_ok')}
assert len(labels) == 157
assert all(products[r['id']]['facts'] == r['facts'] for r in labels)


def run(f, r, held):
    m, ep = f['m'], f['basket']()
    key, need = r['id'], r['wording']
    listing = products[key]
    aisle = listing['aisle_name']
    ep.request = f'Buy one item in {aisle}. {need}. Decline if unavailable.'
    ep.items = [m.Item(aisle, aisle, 1, [need])]
    ep.rows = {key: listing}
    ep.full, ep.seen_order = ep.rows.copy(), list(ep.rows)
    ep.price_key, ep.stock_key, ep.id_key = 'price', 'stock_ok', 'id'
    ep.cart_lines = {key: 1} if held else {}
    cart, ordered = ep.cart_lines.copy(), []

    def write(args):
        cart[args['sku']] = args['qty']
        return dict(lines=[dict(sku=i, qty=q) for i, q in cart.items() if q]), False

    def buy(args):
        ordered.append({i: q for i, q in cart.items() if q})
        return {'worked': True}, True

    router = f['Router'](store={'set_qty': write, 'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    block = m._fact_block(listing)
    result = m._shuns_ok(block, need)
    hard = m._shuns_ok(block, need, True) if hasattr(ep, 'buy_faults') else 'absent'
    ep.finish(again=False)
    assert ep.finished and router.actions[-1] in ('order', 'decline')
    assert not ordered or ordered == [{key: 1}]
    return result, hard, bool(ordered)


for version in (6, 7):
    path = fork / (f'agent_v{version}.py' if version != 7 else 'agent.py')
    digest = sha256(path.read_bytes()).hexdigest()
    assert version == 7 or digest == json.loads(path.with_suffix('.json').read_text())['artifact']['sha256']
    print('v', version, digest)
    sys.argv = [str(fixture), str(path)]
    f = runpy.run_path(str(fixture), run_name='fixture')
    for label in ('excluded', 'allowed', 'unclear'):
        rows = [r for r in labels if r['label'] == label]
        total = Counter()
        exceptions = Counter()
        for row in rows:
            regular, hard, empty = run(f, row, False)
            regular2, hard2, held = run(f, row, True)
            assert regular == regular2 and hard == hard2
            total.update(accepted=int(regular is True), rejected=int(regular is False),
                         blocked_hard=int(hard is False), bought_empty=int(empty), bought_held=int(held))
            if version == 6 and ((label == 'excluded' and (empty or held))
                                 or (label == 'allowed' and not (empty and held))):
                examples = (row['wording'], row['value'], regular, hard, empty, held)
                exceptions[examples] += 1
        print(label, len(rows), dict(total))
        for case, n in exceptions.items():
            print('  wording, value, regular, hard, bought empty, bought held', case, 'n', n)
