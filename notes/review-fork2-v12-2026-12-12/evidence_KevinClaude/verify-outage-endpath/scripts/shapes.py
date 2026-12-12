"""Shapes of checkout/decline observations: keys of final vs non-final calls."""
import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-outage-endpath/scripts')
from load import *

race = sys.argv[1]
BUY = set(sys.argv[2].split(','))
shape = collections.Counter()
ex = {}
for name, ver, val, it, b in runs(race):
    calls = [(s['step_index'], c) for s in b.get('interaction') or [] for c in s.get('calls') or []]
    for k, (i, c) in enumerate(calls):
        if c['tool_name'] in BUY:
            o = c.get('observation')
            final = (k == len(calls) - 1)
            key = (c['tool_name'], final, b.get('termination_code') if final else '-', tuple(sorted(o.keys())) if isinstance(o, dict) else type(o).__name__, c.get('error_code'), c.get('done'))
            shape[key] += 1
            ex.setdefault(key, json.dumps(o)[:300])
for k, v in sorted(shape.items(), key=lambda x: -x[1]):
    print(v, k)
    print('     ', ex[k])
