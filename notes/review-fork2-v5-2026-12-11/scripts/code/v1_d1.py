import sys, gzip, json
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
m, client = load(sys.argv[1])
cat = {}
for line in gzip.open(str(REPO / 'notes/qualifying-replica/data/catalogue.jsonl.gz'), 'rt'):
    r = json.loads(line); d = r.get('detail') or {}
    if d.get('id'): cat[d['id']] = d
def real(ident):
    d = cat[ident]
    return L(ident, d['aisle_name'], d['price'], {k: v for k, v in (d.get('facts') or {}).items() if k != 'warranty_policy'})
jam = [real('p-19e2a107e709'), real('p-021a15295754')]
print({l['item_id']: (l['price'], l['attributes'].get('dietary_needs'), l['attributes'].get('organic')) for l in jam})
ep, shop = episode(m, client, jam, [('jam', 'Jam & Marmalade', 1, ['halal: yes'])], budget=100000, pick='cheapest', steps=20, cart=[('p-19e2a107e709', 1)])
out = ep.pick_swap()
print('D1 pick_swap ->', out[:200])
print('store cart now', {i: q for i, q in shop.cart.items() if q > 0})
