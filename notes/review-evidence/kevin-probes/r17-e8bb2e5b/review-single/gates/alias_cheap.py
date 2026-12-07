import sys, copy, json; sys.argv = ['x', 'none']
sys.path[:0] = ['/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/live', '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/gates']
import lib30 as X
import r17_live_gates as G
L = X.L
TASK = 't-108fbf1075'   # halal cola, CHEAPEST, 450 US cents
def P(label, price, facts):
    return L.Product(id=L._pid(TASK, label), name=f'Qidor Cola {label}', aisle_name='Cola', price=price, stock_ok=True, facts=dict(facts, options='330ml'), role=label)
REL = {'dietary needs': 'trans fat free, organic, halal', 'dietary_needs': 'trans fat free, organic, halal, healthier choice'}   # verbatim released p-19e2a107e709
AGREE = {'dietary needs': 'halal', 'dietary_needs': 'halal'}
BAD = {'dietary needs': 'sugar free', 'dietary_needs': 'sugar free'}
print("halal cola, cheapest; G = released superset pair (cheaper), A = agreeing pair (dearer); correct = G")
for name, cat in (("W150 G200 A250", [P('W', 150, BAD), P('G', 200, REL), P('A', 250, AGREE)]),
                  ("W150 A250 G200 (A listed first)", [P('W', 150, BAD), P('A', 250, AGREE), P('G', 200, REL)])):
    row = []
    for s in G.SLOTS:
        w = X.make_world(TASK, unit='team', terminal='direct', catalog=copy.deepcopy(cat))
        r = X.run(G.ENG[s], w, G.unit_responder(w, 'US cents', X.UNIT_TEAM, 'US cents', relation=G.list_relation), path=G.PATHS[s])
        got = '-'
        if w.orders:
            pid = w.orders[-1]['lines'][0]['id']; got = next(p.role for p in w.products if p.id == pid)
        row.append(f"{s}:{got}{r['steps']}/{r['stage']}")
    print("  ", name, " | ".join(row))
