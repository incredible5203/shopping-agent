# Cheapest-pick tasks of the replica (by goal text) and their verdicts in the v13-v16 single-task smoke runs.
import sys
sys.dont_write_bytecode = True
import json, glob, os
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW
st = RW.Store.get()
E = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
runs = ['run66-f2v13-subject-replica', 'run68-f2v14-subject-replica', 'run72-f2v15-subject-replica', 'run74-f2v16-subject-replica']
res = {r: {x['task']: x for x in map(json.loads, open(f'{E}/{r}/episodes.jsonl'))} for r in runs}
tasks = sorted(res[runs[-1]])
cheap = [t for t in tasks if 'cheapest' in st.tasks[t]['goal_text'].lower()]
print('replica tasks', len(tasks), '| cheapest-pick by goal text', len(cheap))
for t in cheap:
    row = []
    for r in runs:
        x = res[r].get(t) or {}
        ordered = [l['id'] for o in x.get('orders') or [] for l in o.get('lines') or []]
        row.append(f"{r.split('-')[0]}:{(x.get('verdict') or {}).get('category')}:{','.join(ordered)}")
    print(t, *row)
for r in runs:
    print(r, 'correct', sum(1 for x in res[r].values() if (x.get('verdict') or {}).get('category') == 'correct'), 'of', len(res[r]),
          '| cheapest-pick correct', sum(1 for t in cheap if ((res[r].get(t) or {}).get('verdict') or {}).get('category') == 'correct'), 'of', len(cheap))
