import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
eps = load()
ops = collections.Counter()
for e in eps:
    for s in e['steps']:
        if s['tool'] == 'AddToCart':
            ops[str(s['args'].get('OperationType'))] += 1
print('AddToCart ops', ops)
# step counts per task: max and distribution
mx = collections.defaultdict(int)
for e in eps:
    mx[(e['race'], e['task'])] = max(mx[(e['race'], e['task'])], e['nsteps'] or 0)
for r in '49 50 51'.split():
    vals = sorted(v for (rr, t), v in mx.items() if rr == r)
    print(r, 'tasks', len(vals), 'max steps per task: min', vals[0], 'median', vals[len(vals)//2], 'max', vals[-1], collections.Counter(vals).most_common(8))
# message counts per task: max messages any run sent
mm = collections.defaultdict(int)
for e in eps:
    n = sum(1 for s in e['steps'] if ROLE.get(s['tool']) == 'message')
    mm[(e['race'], e['task'])] = max(mm[(e['race'], e['task'])], n)
for r in '49 50 51'.split():
    print(r, 'max messages per task', collections.Counter(v for (rr, t), v in mm.items() if rr == r).most_common())
