"""Per-run E-1/E-2/E-3 rows for train and sasu_v8, using g1_race_measures.load/annotate/endgame unchanged (read-only
on the harvest). Usage: python3 -I -B endgame_rows.py RAW"""
import sys, importlib.util, collections
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('g1m', '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools/g1_race_measures.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
runs = g.load(sys.argv[1]); g.annotate(runs)
tot = collections.Counter()
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8'): continue
    e = g.endgame(r)
    tot[(r['agent'], 'runs')] += 1
    for k, v in zip(('E1', 'E2', 'E3'), e): tot[(r['agent'], k)] += bool(v)
    if any(e):
        first = r['ends'][0] if r['ends'] else None
        win = [(si, sorted(i for i, q in s)) for si, ci, s in r['carts'] if first and (si, ci) < first[:2] and si >= first[0] - g.WINDOW]
        print(r['agent'], r['task'], r['validator'], *[k if v else '--' for k, v in zip(('E1', 'E2', 'E3'), e)], '| first end', first, 'limit', r['limit'],
              '| passed', r['passed'], r['category'], '| window carts', win[-4:])
print(dict(tot))
