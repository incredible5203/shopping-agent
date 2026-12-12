"""All runs of given tasks: group, validator, outcome, steps; plus field pass counts."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-outage-endpath/scripts')
from load import *
race = sys.argv[1]
tasks = sys.argv[2].split(',')
rows = collections.defaultdict(list)
for name, ver, val, it, b in runs(race):
    if b['task_id'] in tasks:
        g = 'sasu_v8' if ver == SASU else 'train_v2' if ver == TRAIN2 else 'train_v1' if ver == TRAIN1 else 'field'
        rows[b['task_id']].append((g, name, (val or '')[:8], b['passed'], b.get('failure_category'), b.get('termination_code'), b['step_count']))
for t in tasks:
    r = rows[t]
    f = [x for x in r if x[0] == 'field']
    print(t, 'field passed', sum(x[3] for x in f), '/', len(f))
    for x in r:
        if x[0] != 'field':
            print('   ', x)
