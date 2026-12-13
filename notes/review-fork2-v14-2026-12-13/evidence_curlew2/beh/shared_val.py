import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Paired comparison on validators an agent pair shares, and two-sided sign tests on task-level differences.
Usage: python3 -I -B shared_val.py RUNS.pkl [...]"""
import collections, math
from common import *


def sign_p(a, b):
    n = a + b; k = max(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n) if n else 1.0


for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    idx = {(r['agent'], r['validator'][:6], r['task']): r for r in runs if r['agent'] in AG}
    vals = {a: {v for (x, v, t) in idx if x == a} for a in AG}
    for other in ('sasu_v8', 'train'):
        for v in sorted(vals['Curlew2'] & vals[other]):
            cw = ow = both = none = 0
            for t in by_task:
                c = idx.get(('Curlew2', v, t)); o = idx.get((other, v, t))
                if not c or not o: continue
                if c['passed'] and not o['passed']: cw += 1
                elif o['passed'] and not c['passed']: ow += 1
                elif c['passed']: both += 1
                else: none += 1
            print(f'  shared validator {v}: Curlew2 vs {other}: only Curlew2 {cw}, only {other} {ow}, both {both}, neither {none}; sign test p={sign_p(cw, ow):.3f}')
        tt = collections.Counter()
        for t, g in by_task.items():
            a = sum(r['passed'] for r in g if r['agent'] == 'Curlew2'); b = sum(r['passed'] for r in g if r['agent'] == other)
            tt['more' if a > b else 'fewer' if a < b else 'same'] += 1
        print(f'  all runs, task level: Curlew2 more {tt["more"]}, fewer {tt["fewer"]} than {other}; sign test p={sign_p(tt["more"], tt["fewer"]):.3f}')
