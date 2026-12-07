from common17 import *
import collections
c = collections.Counter()
for name in ('M0v19', 'M1v17'):
    for task in T.TASKS:
        w = L.LiveWorld(task, terminal='direct')
        r, _ = team_run(name, w, responder_for(name, w))
        c[(name, r.verdict.category)] += 1
print(dict(c))
