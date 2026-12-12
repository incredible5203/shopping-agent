"""For each RS1 false rule-out in race 51: the listing's own record (title + fact block), the clause of ruled_out that fires,
and the shelf statistics behind it (read listings of the item stating a key named after the property)."""
import sys; sys.dont_write_bytecode = True
import os, json, pickle, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
R = [json.loads(l) for l in open('replay51.jsonl')]
eps = {e['eid']: e for e in pickle.load(open('eps51.pkl', 'rb'))}
V = E.Version('v12'); m = V.m
def req(reason): return bool(reason) and not reason.startswith('not read') and not reason.startswith('ERR')
done = set()
rs = sys.argv[1] if len(sys.argv) > 1 else 'RS1'
for r in R:
    if r['rs'] != rs or r['ver'] != 'v12': continue
    for line, d in r['res']['lines'].items():
        if not req(d['ruled_out']) or (r['task'], line) in done: continue
        done.add((r['task'], line))
        e = eps[r['eid']]; calls = E.calls_of(e['body']); k = E.final_buy(calls)
        items = [(s.lower(), s, q, mu) for s, q, mu in r['items']]
        ep, _ = E.build(V, calls, k, items)
        E.set_cart(ep, r['cart'], calls[k]['step'] - 1)
        n = r['owners'][line]; need = d['ruled_out']
        prop, _, value = need.partition(':'); prop = prop.strip(); value = value.strip()
        rec = ep.full.get(line) or {}
        fb = m._fact_block(rec) or {}
        keys = set(rec) | set(fb)
        named_keys = [k2 for k2 in keys if m._names(m._spelled(prop), m._spelled(k2))]
        read = [i for i in ep.named_ids(n) if i in ep.full]
        stating = [i for i in read if any(m._names(m._spelled(prop), m._spelled(k2)) for k2 in set(ep.full[i]) | set(m._fact_block(ep.full[i]) or {}))]
        own = ep.own_values(line, prop)
        print(f'== {r["task"]} {line} need "{need}" (item {n} {items[n-1][1]}) agent {r["agent"]} run {r["run"]}')
        title = rec.get('title') or rec.get('headline_text') or rec.get('heading')
        print('   title:', str(title)[:200])
        print('   fact block:', json.dumps(fb)[:700])
        print('   keys named after prop:', named_keys, '| own values:', own)
        print(f'   shelf: read listings of item {n}: {len(read)}, stating a key named "{prop}": {len(stating)} -> shelf_states={ep.shelf_states(n, prop)}; shelf_says(value)={ep.shelf_says(n, prop, value)}')
        print('   held_under_twin:', ep.held_under_twin(line, prop, value, n), '| twin keys:', sorted(ep.twin_keys(n, prop))[:10])
        print('   states_needs:', ep.states_needs(line, n), '| line_proven:', ep.line_proven(line, n), '| near_need:', ep.near_need(line, n, True, True))
        # value present anywhere in the record text?
        blob = json.dumps(rec).lower()
        print('   value words in record text:', {w: (w in blob) for w in re.findall(r'[a-z0-9.]+', value.lower())})
