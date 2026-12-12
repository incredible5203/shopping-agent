import sys; sys.dont_write_bytecode = True
import os, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E, clause as C
V = E.Version('v12')
SRC = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/'
eps = {e['eid']: e for e in pickle.load(open(SRC + 'rc3-data/eps50.pkl', 'rb'))}
rows = [json.loads(l) for l in open(SRC + 'r2-replay/replay_all.jsonl')]
seen = set()
for r in rows:
    if r['rs'] != 'RS1' or r['ver'] != 'v8' or r['race'] != 50: continue
    rl = r['res']['ruled_lines_read']
    if not isinstance(rl, list) or not rl: continue
    for line, n, reason in rl:
        if (r['task'], line) in seen: continue
        seen.add((r['task'], line))
        e = eps[r['eid']]; calls = E.calls_of(e['body']); k = E.final_buy(calls)
        items = [(s.lower(), s, q, mu) for s, q, mu in r['items']]
        ep, _ = E.build(V, calls, k, items)
        E.set_cart(ep, r['cart'], calls[k]['step'] - 1)
        c = C.clause_of(ep, line, n, M=V.m)
        prop = reason.partition(':')[0].strip()
        rec = ep.full.get(line) or {}
        print(r['task'], line, c, '| own values', ep.own_values(line, prop), '| title', str(rec.get('title') or rec.get('name') or rec.get('heading') or rec.get('product_title') or '')[:110])
        print('      facts', json.dumps(V.m._fact_block(rec) or {})[:400])
