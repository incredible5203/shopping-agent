import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""For a task: each run's search calls in order (query, dept, paged) and the call at which an accepted listing first
appeared in a result. Usage: python3 -I -B findpage.py RUNS.pkl TASK"""
import json, re
from common import *
runs, by_task, vocab, spread, held, shape, accepted = prepare(sys.argv[1])
t = sys.argv[2]
acc = accepted[t]
print(t, shape[t], 'accepted', sorted(acc))
for r in by_task[t]:
    if r['agent'] not in AG: continue
    seq = []; hit = None; k = 0
    for role, name, a, obs, m, rep in r['calls']:
        if role == 'search':
            k += 1
            ids = set(re.findall(r'p-[0-9a-f]{12}', json.dumps(obs)))
            q = ' '.join(f'{x}={y}' for x, y in a.items())
            seq.append(q[:60])
            if hit is None and ids & acc:
                hit = (k, q[:80])
    print(f"-- {r['agent']} [{r['validator'][:6]}] {r['category']} {r['termination']} searches={k} accepted first shown at search #{hit}")
    print('     ' + ' || '.join(seq)[:900])
