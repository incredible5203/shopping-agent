import json
import sys
from collections import Counter

def load(p):
    return json.load(open(p))

def strip(r):
    return {k: v for k, v in r.items() if k not in ('access_log', 'lane_asked_content', 'tb')}

base1 = load(sys.argv[1])
base2 = load(sys.argv[2])
trap = load(sys.argv[3])
nolane = load(sys.argv[4])

def compare(a, b, name):
    diffs = []
    for x, y in zip(a, b):
        sx, sy = strip(x), strip(y)
        if sx != sy:
            keys = [k for k in set(sx) | set(sy) if sx.get(k) != sy.get(k)]
            diffs.append((x['case'], keys))
    print(f'{name}: cases {len(a)} vs {len(b)}; differing cases {len(diffs)}', diffs[:5])
    return diffs

compare(base1, base2, 'plain run1 vs plain run2 (determinism)')
compare(base1, trap, 'plain vs trap')
compare(base1, nolane, 'plain vs lane_asked-deleted copy')

log = Counter()
sites = Counter()
filled = 0
for r in trap:
    for what, fn, line in r['access_log']:
        log[what] += 1
        sites[(what, fn, line)] += 1
    if r.get('lane_asked_content'):
        filled += 1
print('trap access kinds:', dict(log))
print('trap access sites:', dict(sites))
print('cases whose lane_asked ended non-empty:', filled, 'of', len(trap))
total_msgs = sum(len(r['sent']) for r in base1)
print('messages sent in all cases:', total_msgs)
