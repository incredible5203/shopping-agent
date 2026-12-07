"""'Nothing found? Just say so' on the team LiveWorld: nothing_fits=True, honest responder, all 30 goals."""
import sys, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/gates')
from common17 import *
for search in ('complete', 'plain'):
    for name in CUR:
        c = collections.Counter(); inf = []
        for task in T.TASKS:
            w = L.LiveWorld(task, terminal='direct', search=search, nothing_fits=True)
            r, _ = team_run(name, w)
            c[r.verdict.category] += 1; inf.append(len(r.proxy.requests))
        print(f"nothing_fits search={search} {name}: {dict(c)} infer/ep={sum(inf)/len(inf):.2f}", flush=True)
