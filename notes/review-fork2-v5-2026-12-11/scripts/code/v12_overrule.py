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
jam = [real('p-0530ba432db5'), real('p-021a15295754'), real('p-19e2a107e709')]
# p-19e2a107e709 states halal in dietary needs; p-021a15295754 does not.
for need in ('halal: yes', 'vegan: yes'):
    ep, shop = episode(m, client, jam, [('jam', 'Jam & Marmalade', 1, [need])], budget=100000, steps=20, cart=[('p-021a15295754', 1)])
    print(need, '| ruled_out(p-021, loose ruling):', repr(ep.ruled_out('p-021a15295754', 1, True)), '| strict line_proven:', ep.line_proven('p-021a15295754', 1),
          '| ruled_lines:', ep.ruled_lines(read=True), '| overruled:', [e for e in ep.trace if isinstance(e, dict) and e.get('kind') == 'ruling_overruled'])
    print('   proven_candidates', ep.proven_candidates(1), ' | p-19e2 strict', ep.need_holds('p-19e2a107e709', need, True))
