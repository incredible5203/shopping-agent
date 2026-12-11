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
    return L(ident, d['aisle_name'], d['price'], {k: v for k, v in (d.get('facts') or {}).items() if k not in ('warranty_policy',)})

def probe(tag, listings, need, shelf, extra_needs=()):
    items = [('thing', shelf, 1, [need, *extra_needs])]
    ep, shop = episode(m, client, listings, items, budget=100000, steps=30)
    res = {l['item_id']: ep.need_holds(l['item_id'], need, True) for l in listings}
    binds = [e for e in ep.trace if isinstance(e, dict) and e.get('kind') == 'bound_key']
    pool = ep.proven_candidates(1)
    basket = ep.proven_basket()
    print(f'{tag}: need {need!r} strict-proven {res} | binding {[(b["prop"], b["keys"]) for b in binds]} | proven_candidates {pool} | proven_basket {basket}')
    return ep, shop

# 1. Jam: halal / vegan / sugar free as yes-values -> bound to 'organic'
jam = [real('p-0530ba432db5'), real('p-021a15295754'), real('p-054cf63e792a')]
for need in ('halal: yes', 'vegan: yes', 'sugar free: yes', 'no added sugar: yes'):
    probe('jam', jam, need, 'Jam & Marmalade')
# D2 actually orders it
ep, shop = episode(m, client, jam, [('jam', 'Jam & Marmalade', 1, ['halal: yes'])], budget=100000, steps=12)
ep.order_proven('refuse call')
print('   D2 order for halal: yes ->', bought(shop))
# 2. part requirement bound to the whole-item key (synthetic but realistic keys)
bins = [L('p-t1', 'Trash Cans and Bags', 2500, {'material': 'stainless steel', 'lid type': 'pedal', 'capacity': '30 l'}),
        L('p-t2', 'Trash Cans and Bags', 900, {'material': 'plastic', 'lid type': 'swing', 'capacity': '30 l'})]
probe('trash can', bins, 'lid: stainless steel', 'Trash Cans and Bags')
glasses = [L('p-g1', 'Sunglasses', 900, {'color': 'brown', 'frame type': 'full rim', 'shape': 'round'}),
           L('p-g2', 'Sunglasses', 800, {'color': 'black', 'frame type': 'rimless', 'shape': 'square'})]
probe('glasses', glasses, 'lens color: brown', 'Sunglasses')
hood = [L('p-s1', 'Sweatshirts and Hoodies', 900, {'color': 'grey', 'material': 'fleece', 'fit': 'regular'}),
        L('p-s2', 'Sweatshirts and Hoodies', 700, {'color': 'black', 'material': 'cotton', 'fit': 'loose'})]
probe('hoodie', hood, 'lining: fleece', 'Sweatshirts and Hoodies')
probe('hoodie', hood, 'trim: black', 'Sweatshirts and Hoodies')
