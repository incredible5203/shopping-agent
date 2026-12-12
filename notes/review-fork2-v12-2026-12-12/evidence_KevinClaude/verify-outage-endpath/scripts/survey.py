"""Survey: final-call tool names of placed_order / declined episodes, and shapes of non-final checkout observations."""
import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-outage-endpath/scripts')
from load import *

race = sys.argv[1]
final_tool = collections.Counter()
calls_all = collections.Counter()
for name, ver, val, it, b in runs(race):
    calls = [(s['step_index'], c) for s in b.get('interaction') or [] for c in s.get('calls') or []]
    for _, c in calls:
        calls_all[c['tool_name']] += 1
    if calls:
        final_tool[(b.get('termination_code'), calls[-1][1]['tool_name'])] += 1
for k, v in sorted(final_tool.items(), key=lambda x: -x[1]):
    print(k, v)
print(len(calls_all), 'tool names')
print(sorted(calls_all.items(), key=lambda x: -x[1]))
