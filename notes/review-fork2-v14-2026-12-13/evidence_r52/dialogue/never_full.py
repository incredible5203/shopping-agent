"""Held points never listed, on runs that used the world's full question budget only, task-paired train - sasu_v8,
by shape. Usage: python3 -I -B never_full.py ANN_PKL"""
import sys, collections, pickle, math
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
budget = {w: collections.Counter(len(r['msgs']) for r in runs if r['world'] == w).most_common(1)[0][0] for w in {r['world'] for r in runs}}
nq = lambda r: sum(1 for m in r['msgs'] if m['props'])
by = collections.defaultdict(list)
for r in runs: by[r['task']].append(r)
def sign_p(a, b):
    n = a + b; k = min(a, b)
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
for sh in ('one', 'several', 'all'):
    for k in ('never', 'heard'):
        diffs = []
        for t, g in by.items():
            if sh != 'all' and g[0]['shape'] != sh: continue
            A = [r for r in g if r['agent'] == 'train' and nq(r) >= budget[r['world']]]
            B = [r for r in g if r['agent'] == 'sasu_v8' and nq(r) >= budget[r['world']]]
            if not A or not B or not g[0]['held2']: continue
            f = (lambda r: len(r['held2'] - r['asked'])) if k == 'never' else (lambda r: len(r['held2'] & r['heard2']))
            diffs.append(sum(map(f, A)) / len(A) - sum(map(f, B)) / len(B))
        pos = sum(d > 0 for d in diffs); neg = sum(d < 0 for d in diffs)
        print(f'  {sh:7s} {k:6s} full-budget runs: train - sasu {sum(diffs):+.1f} over {len(diffs)} tasks with held points ({pos}/{neg} p={sign_p(pos, neg):.3f})')
