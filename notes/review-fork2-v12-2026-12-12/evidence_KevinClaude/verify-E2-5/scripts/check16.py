import pickle, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/scripts')
from trace import *
n = 0
for e in eps:
    b = e['body']
    if not b['passed'] or b['termination_code'] != 'placed_order': continue
    rows = track(calls_of(b))
    if final_purchase(b, rows) is None:
        n += 1
        calls = calls_of(b)
        tail = [(r['step'], r['name'], r['status'], json.dumps(calls[r['i']]['obs'])[:200]) for r in rows[-3:]]
        if n <= 6: print(e['agent'], b['task_id'], tail)
print(n)
