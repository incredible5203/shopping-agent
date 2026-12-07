import sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from rc17 import *
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi/tf6')
import common_tf6 as CT
for n, p in ALL: CT.tp.AGENTS[n] = str(p)
PREF = 'I strongly prefer the red BL22B'
c = CT.T.contract(None, PREF); c['predicates'][0]['quote'] = PREF; c['predicates'][1]['quote'] = PREF; c['fallbacks'] = []
w = CT.T.World('normal', 'recorded', 'I need headphones at or below 459 PHP, in stock. ' + PREF + '.'); w.max_steps = 30
out = CT.T.run('M0v20', w, [c])
print(out[0], out[8])
for o in w.observations[:2]:
    import json; print(json.dumps(o)[:1500])
