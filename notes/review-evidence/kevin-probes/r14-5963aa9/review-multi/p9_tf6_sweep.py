"""P9: TF6 recorded-shape stockout. Reuses r13 review-multi/tf6_trigger.py (World, contract, run) unchanged.
A) real request + honest trigger quote (full / short): normal, stockout, event_other -> outcome at max_steps 30 and
   full sweep of max_steps 1..30 for the minimum limit that still buys (normal) / that buys anything (stockout).
B) synthetic accepted trigger: proper loss / normal / unrelated event -> full sweep.
Event occurrence is asserted from world.events / the add_to_cart trace."""
import sys, os
sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-multi')
import tf6_trigger as T
tp = T.tp
OLD = {'M0': '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r14-5963aa9/review-multi/old/agent_v16.py',
       'M1': '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r14-5963aa9/review-multi/old/agent_v1_v14.py'}
CUR = dict(tp.AGENTS)
TR = lambda quote, f=0, t=1: {'kind': 'selected_offer_loss', 'quote': quote, 'from_tier': f, 'to_tier': t}
FULL = 'If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models'
SHORT = 'If that exact color/model disappears'
real_q = tp.PublicTF6('normal').query
SYN = T.SYN_SENT
syn_q = real_q.replace('If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models.',
                       SYN + ' Keep the budget and stock requirement firm; try another color of the same model before changing models.')

def once(agent, scenario, query, seq, steps):
    w = T.World(scenario, 'recorded', query); w.max_steps = steps
    out, n, blocked, ep, fails, compiles, viol, err, acts = T.run(agent, w, seq)
    red_added = any(a.startswith('add_to_cart') and '4329-4' in a for a in acts)
    return out, n, blocked, viol, err, len(w.events), red_added, acts

def sweep(agent, scenario, query, seq, want):
    res = {}
    for s in range(1, 31):
        out = once(agent, scenario, query, seq, s)[0]
        res[s] = out
    ok = [s for s, o in res.items() if want(o)]
    mono = ok and all(want(res[s]) for s in range(min(ok), 31))
    return (min(ok) if ok else None), mono, sorted(set(res.values()))

versions = [('cur', CUR)] + ([('old', OLD)] if '--old' in sys.argv else [])
for vname, paths in versions:
    tp.AGENTS.update(paths)
    for agent in ('M0', 'M1'):
        print(f'\n===== {agent} ({vname}) =====', flush=True)
        rows = [
          ('A full normal', 'normal', real_q, [T.contract(TR(FULL))], lambda o: o.endswith('/red')),
          ('A full stockout', 'stockout', real_q, [T.contract(TR(FULL))], lambda o: o.startswith('BUY')),
          ('A full event_other', 'event_other', real_q, [T.contract(TR(FULL))], lambda o: o.endswith('/red')),
          ('A short normal', 'normal', real_q, [T.contract(TR(SHORT))], lambda o: o.endswith('/red')),
          ('A short stockout', 'stockout', real_q, [T.contract(TR(SHORT))], lambda o: o.startswith('BUY')),
          ('A no-trigger normal', 'normal', real_q, [T.contract(None)], lambda o: o.endswith('/red')),
          ('B syn proper loss', 'stockout', syn_q, [T.contract(TR(SYN), 'I strongly prefer the red BL22B')], lambda o: o.endswith('/beige')),
          ('B syn normal', 'normal', syn_q, [T.contract(TR(SYN), 'I strongly prefer the red BL22B')], lambda o: o.endswith('/red')),
          ('B syn event_other', 'event_other', syn_q, [T.contract(TR(SYN), 'I strongly prefer the red BL22B')], lambda o: o.endswith('/red')),
        ]
        for label, sc, q, seq, want in rows:
            out, n, blocked, viol, err, nev, red_added, acts = once(agent, sc, q, seq, 30)
            mn, mono, outs = sweep(agent, sc, q, seq, want)
            print(f'{label:22s} @30 -> {out:26s} steps={n:2d} events={nev} red_added={red_added} blocked={blocked} viol={viol} err={err} | min_limit={mn} monotone={mono} outcomes={outs}', flush=True)
            if label in ('A full stockout', 'B syn proper loss', 'B syn event_other'): print('      acts=', acts)
