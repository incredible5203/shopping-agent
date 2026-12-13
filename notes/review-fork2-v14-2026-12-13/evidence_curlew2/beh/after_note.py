import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Print each run's calls from the first world note to the end (with the note), for a task.
Usage: python3 -I -B after_note.py RUNS.pkl TASK [W]"""
import json, re
from common import *
from events import first_event
runs, by_task, vocab, spread, held, shape, accepted = prepare(sys.argv[1])
t = sys.argv[2]; w = int(sys.argv[3]) if len(sys.argv) > 3 else 200
print(t, 'accepted', sorted(accepted[t]))
for r in by_task[t]:
    if r['agent'] not in AG: continue
    e = first_event(r)
    print(f"-- {r['agent']} [{r['validator'][:6]}] {r['category']} order={sorted(r['order'])}")
    if not e: print('   no note'); continue
    k = e[0]
    pre = r['calls'][k]
    print(f"   NOTE on {pre[1]} ({e[1]}): {' | '.join(e[2])[:w]}")
    for role, name, a, obs, m, rep in r['calls'][k + 1:]:
        o = json.dumps(obs, ensure_ascii=False)
        if role == 'search': o = f"{len(set(re.findall(r'p-[0-9a-f]{12}', o)))} ids"
        print(f"   {role:9s} {name} {json.dumps(a, ensure_ascii=False)[:90]} -> {o[:w]}")
