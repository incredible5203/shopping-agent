"""Per-task step_count maxima across all runs (to infer step limits), for given tasks."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-outage-endpath/scripts')
from load import *
race = sys.argv[1]
tasks = set(sys.argv[2].split(','))
steps = collections.defaultdict(list)
for name, ver, val, it, b in runs(race):
    if b['task_id'] in tasks:
        steps[b['task_id']].append((b['step_count'], b.get('termination_code'), b.get('end_reason')))
for t in sorted(steps):
    s = sorted(steps[t], key=lambda x: -x[0])
    print(t, 'n', len(s), 'max', s[0], 'top5', [x[0] for x in s[:5]], 'end reasons', collections.Counter(x[2] for x in s).most_common(4), 'terms', collections.Counter(x[1] for x in s).most_common(4))
