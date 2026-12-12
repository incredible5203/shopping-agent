"""Clause attribution for RS1 ruled lines: re-evaluate each branch of ruled_out with the agent's own helpers."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-gatechk')
import json, pickle, collections, rp
STATE = 'not read, not priced or not on the shelf'
R = [json.loads(l) for l in open('replay.jsonl')]
eps = {r: {e['eid']: e for e in pickle.load(open('eps%d.pkl' % r, 'rb'))} for r in (49, 50)}
C = pickle.load(open('carts.pkl', 'rb'))
def clause(ep, m, ident, number, need, read):
    rec = ep.full.get(ident) or {}
    keys = set(rec) | set(m._fact_block(rec) or {})
    prop, _, value = need.partition(':')
    prop, value = prop.strip(), m._bare_value(value).strip()
    named = any(m._names(m._spelled(prop), m._spelled(k)) for k in keys)
    ss = ep.shelf_states(number, prop)
    hut = ep.held_under_twin(ident, prop, value, number) if hasattr(ep, 'held_under_twin') else None
    own = ep.own_values(ident, prop)
    nh = [m._near_holds(value, v, m._ignored(prop)) for v in own]
    says = ep.shelf_says(number, prop, value)
    gap = ep.near_need(ident, number, True, read, False)
    if prop and ss and not named and not hut: c = 'key-absent'
    elif own and value and not any(nh) and says: c = 'own-value'
    elif gap: c = 'near_need gap:' + str(gap[0])
    else: c = '??'
    return c, {'key_named': named, 'shelf_states': ss, 'held_under_twin': hut, 'own': own, 'shelf_says': says, 'gap': gap}
out = collections.Counter(); ex = {}
for r in R:
    if r['rs'] != 'RS1' or r['v'] not in ('v0', 'v8'): continue
    for l, d in r['lines'].items():
        if not d['ro'] or d['ro'] == STATE: continue
        e = eps[r['race']][r['eid']]; c = C[r['eid']]; calls = rp.ep_calls(e['body'])
        items = [(s.lower(), s, 1, mu) for s, mu in r['items']]
        ep, _ = rp.make(r['v'], calls, c['lastidx'], items); rp.put_cart(ep, r['cart'], c['step'] - 1)
        m, _ = rp.load(r['v'])
        n = r['owner'][l]
        for read in (False, True):
            cl, info = clause(ep, m, l, n, d['ro'], read)
            k = (r['v'], r['task'], l, d['ro'], 'read' if read else 'noread', cl)
            out[k] += 1; ex.setdefault(k, info)
for k, n in sorted(out.items()):
    print(k, n, '|', json.dumps(ex[k], default=str)[:260])
