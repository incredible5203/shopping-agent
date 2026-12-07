"""Step-limit sweep 1..38 on the team LiveWorld (honest responder), M0/M1 current, three regimes, six goals."""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/gates')
from common17 import *
GOALS6 = ['t-0040fbe66b', 't-32cbbe307e', 't-fc0b16b797', 't-20fcb00ff0', 't-56b3551396', 't-6d9462687c']
REG = {'direct_complete': dict(search='complete', terminal='direct'), 'trolley_wesley_complete': dict(search='complete', terminal='wesley'),
       'direct_plain': dict(search='plain', terminal='direct')}
for reg, kw in REG.items():
    for name in CUR:
        for task in GOALS6:
            res = {}
            for s in range(1, 39):
                w = L.LiveWorld(task, max_steps=s, **kw)
                r, _ = team_run(name, w)
                res[s] = (r.verdict.category, len(w.calls), bool(r.error), r.hung)
            ok = [s for s, v in res.items() if v[0] == 'correct']
            mn = min(ok) if ok else None
            mono = bool(ok) and all(res[s][0] == 'correct' for s in range(mn, 39))
            bad = sorted({v[0] for v in res.values() if v[0] not in ('correct', 'did_not_finish')})
            over = [s for s, v in res.items() if v[1] > s]
            print(f"{reg:24s} {name} {task} cheap={int(bool(L.GOAL_SPECS[task].get('cheapest')))} min={mn} monotone={mono} bad={bad} overrun={over} errs={sum(v[2] for v in res.values())} hung={sum(v[3] for v in res.values())} @38={res[38][0]}/{res[38][1]}", flush=True)
