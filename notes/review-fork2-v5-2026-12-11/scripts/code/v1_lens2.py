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
listings = [real('p-471b7a6b143c'), real('p-2657eca42bec')]
need = 'lens color: clear or multicolor'
ep, shop = episode(m, client, listings, [('prescription glasses', 'Prescription glasses', 1, [need])], budget=2150, steps=38)
print('strict', {l['item_id']: ep.need_holds(l['item_id'], need, True) for l in listings}, '| bindings', [(e['prop'], e['keys']) for e in ep.trace if isinstance(e, dict) and e.get('kind') == 'bound_key'], '| basket', ep.proven_basket())
