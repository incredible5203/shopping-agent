import sys, json
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E
from test_six_candidate_r16_multi_live_acceptance import honest_contract
import r16_live_worlds as L
P = {"M0": "/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py", "M1": "/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py"}
for slot in P:
    for t in ['t-0040fbe66b','t-20fcb00ff0','t-fc0b16b797']:
        w = L.LiveWorld(t, search='complete')
        c = honest_contract(w, slot)
        r = E.e2e(slot, P[slot], t, [c], world=w)
        print(slot, t, 'HONEST', E.short(r))
