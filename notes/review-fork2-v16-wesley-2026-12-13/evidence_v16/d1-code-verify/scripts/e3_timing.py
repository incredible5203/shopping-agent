# For every train/sasu_v8 run flagged E-1..E-3 in a race: step of the in-and-out (B) write, steps left before it (limit = max
# steps any run of the task reached, as g1_race_measures uses), and which fork entry guards it satisfies at tail()=1:
# pick_swap needs left > tail+1; silent_hold needs left >= tail+12.
import sys
sys.dont_write_bytecode = True
import importlib.util
spec = importlib.util.spec_from_file_location('g1m', '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools/g1_race_measures.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
runs = g.load(sys.argv[1]); g.annotate(runs)
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8'): continue
    e = g.endgame(r)
    if not any(e): continue
    first = r['ends'][0] if r['ends'] else None
    win = [(si, s) for si, ci, s in r['carts'] if first and (si, ci) < first[:2] and si >= first[0] - g.WINDOW]
    b = next(((win[i + 1][0]) for i in range(len(win) - 2) if win[i][1] == win[i + 2][1] and win[i + 1][1] != win[i][1]), None)
    left = r['limit'] - b if b is not None else None
    print(r['agent'], r['task'], r['validator'], 'E', [int(x) for x in e], 'passed', r['passed'], r['category'], '| B write at step', None if b is None else b + 1,
          'limit', r['limit'], 'left before', left, '| pick_swap entry ok', None if left is None else left > 2, '| silent_hold entry ok', None if left is None else left >= 13)
