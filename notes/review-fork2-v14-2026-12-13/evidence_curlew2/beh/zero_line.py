import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Controlled test: same task, same final order; does a run whose cart ever held a listing that is not in the final order
(a removed line, count 0) pass less often? Also by agent: share of placed runs with a removed line.
Usage: python3 -I -B zero_line.py RUNS.pkl [...]"""
import collections
from common import *
for path in sys.argv[1:]:
    runs = pickle.load(open(path, 'rb'))
    print('==', path)
    groups = collections.defaultdict(list)
    for r in runs:
        if r['placed'] and r['order']:
            removed = bool(set(r['carted']) - set(r['order']))
            groups[(r['task'], r['order'])].append((removed, r['passed'], r['category']))
    tab = collections.Counter(); mixed = 0
    for k, g in groups.items():
        if len({x[0] for x in g}) == 2:
            mixed += 1
            for removed, p, c in g:
                tab[(removed, p)] += 1
    print(f'  groups (task, identical order) with both removed-line and clean runs: {mixed}')
    for removed in (False, True):
        n = tab[(removed, True)] + tab[(removed, False)]
        print(f'    removed line={removed!s:5s}: runs {n}, passed {tab[(removed, True)]} ({tab[(removed, True)] / max(n, 1):.0%})')
    for a in AG:
        mine = [r for r in runs if r['agent'] == a and r['placed']]
        rem = [r for r in mine if set(r['carted']) - set(r['order'])]
        print(f'  {a:8s} placed {len(mine)}, with a removed line {len(rem)} ({len(rem) / len(mine):.0%}); pass rate removed {sum(r["passed"] for r in rem) / max(1, len(rem)):.0%} vs clean {sum(r["passed"] for r in mine if r not in rem) / max(1, len(mine) - len(rem)):.0%}')
