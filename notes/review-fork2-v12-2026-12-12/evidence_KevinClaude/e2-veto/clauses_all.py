"""Clause of every v12 hold on an accepted line: field replay (RS1, races 49-51) and own-run checkouts (OWN, races 49-51)."""
import sys; sys.dont_write_bytecode = True
import os, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E, clause as C
V = E.Version('v12')
SRC = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/'
EPS = {}
def eps_of(race):
    if race not in EPS:
        L = pickle.load(open('eps51.pkl' if race == 51 else SRC + f'rc3-data/eps{race}.pkl', 'rb'))
        EPS[race] = {e['eid']: e for e in L}
    return EPS[race]
rows = [json.loads(l) for l in open(SRC + 'r2-replay/replay_all.jsonl')] + [json.loads(l) for l in open('replay51.jsonl')]
cnt = collections.Counter(); per = {}
for r in rows:
    if r['rs'] != 'RS1' or r['ver'] not in ('v8', 'v12') or (r['race'] == 51 and r['ver'] != 'v12'): continue
    rl = r['res']['ruled_lines_read']
    if not isinstance(rl, list) or not rl: continue
    e = eps_of(r['race'])[r['eid']]; calls = E.calls_of(e['body']); k = E.final_buy(calls)
    items = [(s.lower(), s, q, mu) for s, q, mu in r['items']]
    ep, _ = E.build(V, calls, k, items)
    E.set_cart(ep, r['cart'], calls[k]['step'] - 1)
    for line, n, reason in rl:
        c = C.clause_of(ep, line, n, M=V.m)
        cnt[(r['race'], c[0])] += 1
        per.setdefault((r['race'], r['task'], line), (c, reason))
print('RS1 field replay, accepted lines held at checkout, by clause (line-episodes):')
for k, v in sorted(cnt.items()): print('  ', k, v)
print('unique (race, task, listing):')
u = collections.Counter((k[0], v[0][0]) for k, v in per.items())
for k, v in sorted(u.items()): print('  ', k, v)
for k, v in sorted(per.items()): print('    ', k, v)
