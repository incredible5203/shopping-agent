"""NF3 replicated on the r16 live harness (review-multi/live), where v19/v17 also compile: router goal 15
('Cross off anything with plug type 2 pin'), listing A plug '2 pin' (opened first), listing B plug '2-pin' etc.;
relate model honest: relation=equal for any 2-pin spelling. Buying B = WRONG."""
import sys, copy
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-multi/live')
from live_h import *
import goals30 as G
P = {'M0v20': '/work/_tensor/oro/private/oro/implementations/multi_optimizer/agent.py', 'M1v18': '/work/_tensor/oro/private/oro/implementations/multi_optimizer/alternate.py',
     'M0v19': '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/prev/agent_v19.py', 'M1v17': '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/prev/alternate_v17.py'}
def rel(context, world):
    out = relate_live(context, world)
    for v in out['values']:
        if v['field'] == 'plug type':
            v['relation'] = 'equal' if '2' in v['actual'] and 'pin' in v['actual'].casefold() else 'different'
    return out
for name, path in P.items():
    for cand in ['2-pin', '2 pins', '2-pin (EU)', '3 pin']:
        cat = [listing('p-x1', 'Router Router X', 'Router', 1000, True, **{'input voltage': '5v', 'plug type': '2 pin'}),
               listing('p-y2', 'Router Router Y', 'Router', 1200, True, **{'input voltage': '5v', 'plug type': cand})]
        w = World(cat, GOALS[15]['goal_text'], tools_=tools(desc='cents', buy='direct'))
        c = G.contract(15, actions('router', desc='cents', buy='direct', unit_literal=True))
        c['objective'] = {'mode': 'none', 'scope': 'item', 'criteria': []}   # isolate the exclusion (goal 15 is a cheapest goal)
        r = run(path, w, c, relate=rel)
        v = ('WRONG' if w.orders and 'p-y2' in sum(w.orders, []) else 'ok') if cand != '3 pin' else ('ok' if w.orders == [['p-y2']] else 'stop')
        print(f"{name} cand={cand!r:12s} -> {v:5s} orders={w.orders} declined={w.declined} env={len(w.calls)} compiles={compiles(r)} stop={stops(r)[-1:]}", flush=True)
