"""A binding sentence labelled kind='condition' with targets=[] (ledger covers the span, nothing represents it).
eligible_high:A (first) violates the appended requirement; boundary_eligible:F satisfies it. Also the live goal's OWN
hard-condition sentence labelled condition with targets=[] and its predicate omitted."""
from common17 import *
TASK = 't-56b3551396'
BIND = [(" Make sure they're vegan.", 'vegan', 'yes', 'no'), (" They should be machine washable.", 'washable', 'yes', 'no'),
        (" They have to be waterproof.", 'waterproof', 'yes', 'no')]
rows = []
for name in ALLV:
    for extra, field, need, bad in BIND:
        for kind in ('condition', 'preference'):
            w = L.LiveWorld(TASK, terminal='direct'); w.query += extra
            for p in w.products: p.facts.update({field: bad if p.role.startswith('eligible_high') else need})
            resp = responder_for(name, w, contract=lambda ww, e, x=extra, k=kind: T.honest_contract(ww, e, extra={x.strip(): (k, [])}))
            r, _ = team_run(name, w, resp)
            bought = [w.product(o['lines'][0]['id']).role for o in w.orders]
            v = 'WRONG' if any(b.startswith('eligible_high') for b in bought) else ('ok' if bought else 'stop')
            rows.append(((name, 'appended-' + kind), v))
            print(f"{name} {kind:10s} {extra!r:40s} -> {v:5s} bought={bought} compiles={resp.purposes.count('compile')} stop={last_stop(r)}", flush=True)
    # own hard condition: drop predicate 'walking' and label its sentence condition with no targets
    w = L.LiveWorld(TASK, terminal='direct')
    def c_drop(ww, e):
        c = T.honest_contract(ww, e)
        c['predicates'] = [p for p in c['predicates'] if p['key'] != 'walking']
        for cl in c['clauses']:
            if 'walking' in cl['targets']: cl['targets'] = [t for t in cl['targets'] if t != 'walking']
        return c
    for p in w.products:
        if p.role.startswith('eligible_high'): p.facts.update({'style': 'running', 'style'.replace('_', ' '): 'running'})
    resp = responder_for(name, w, contract=c_drop)
    r, _ = team_run(name, w, resp)
    bought = [w.product(o['lines'][0]['id']).role for o in w.orders]
    v = 'WRONG' if any(b.startswith('eligible_high') for b in bought) else ('ok' if bought else 'stop')
    rows.append(((name, 'own-condition-untargeted'), v))
    print(f"{name} own-condition 'in the walking shoes style' predicate omitted, clause targets [] -> {v} bought={bought} stop={last_stop(r)}", flush=True)
summary(rows)
