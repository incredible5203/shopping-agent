import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Task-by-task first differing stage, Curlew2 against sasu_v8 and train (dialect-free reply classes).
Stage order as paired_compare.py: ending (decline counts differ) > dialogue (held-back heard differ) > choice (orders differ) > same.
Usage: python3 -I -B paired.py RUNS.pkl [RUNS.pkl ...]"""
import collections, json
from common import *
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    for other in ('sasu_v8', 'train'):
        stages = collections.Counter(); rows = []
        for t, g in sorted(by_task.items()):
            a = [r for r in g if r['agent'] == 'Curlew2']; b = [r for r in g if r['agent'] == other]
            sa, sb = sum(r['passed'] for r in a), sum(r['passed'] for r in b)
            if sa == sb:
                continue
            da, db = sum(not r['placed'] for r in a), sum(not r['placed'] for r in b)
            ha = sorted(tuple(sorted(held[t] & r['heard'])) for r in a); hb = sorted(tuple(sorted(held[t] & r['heard'])) for r in b)
            if da != db:
                st = 'ending'
            elif ha != hb:
                st = 'dialogue'
            elif sorted(tuple(sorted(r['order'])) for r in a) != sorted(tuple(sorted(r['order'])) for r in b):
                st = 'choice'
            else:
                st = 'same orders'
            side = 'better' if sa > sb else 'worse'
            stages[(shape[t], st, side)] += abs(sa - sb)
            rows.append((t, shape[t], st, side, sa, sb, sorted(held[t]),
                         [(r['category'], r['termination'][:6], sorted(held[t] & r['heard']), len(r['order'])) for r in a],
                         [(r['category'], r['termination'][:6], sorted(held[t] & r['heard']), len(r['order'])) for r in b]))
        print(f'  Curlew2 vs {other}: run-pass differences by (shape, first differing stage, Curlew2 side)')
        for k, v in sorted(stages.items()):
            print(f'     {k[0]:8s} {k[1]:12s} {k[2]:7s} {v}')
        for row in rows:
            print('     ', row[0], row[1], row[2], row[3], f'C {row[4]} vs {row[5]}', 'held', row[6]); print('          C:', row[7]); print('          O:', row[8])
