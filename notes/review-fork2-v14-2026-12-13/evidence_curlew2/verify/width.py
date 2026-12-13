"""Question widths and reply classes by world and width bucket, per agent; questions per run.
Usage: python3 -I -B width.py PKL"""
import sys, collections
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/cw/verify')
from carry import prep, ordered
runs, by, shape = prep(sys.argv[1])
print('==', sys.argv[1])
qpr = collections.defaultdict(list)
tab = collections.defaultdict(collections.Counter)
wpace = collections.defaultdict(collections.Counter)
lastw = collections.defaultdict(collections.Counter)
for r in runs:
    qs = [ordered(m) for m, _ in r['pairs']]
    qpr[r['agent']].append(len(r['pairs']))
    w = (r['body'] or {}).get('family')
    nq = [i for i, q in enumerate(qs) if q]
    for i, q in enumerate(qs):
        if not q: continue
        b = '1' if len(q) == 1 else '2' if len(q) == 2 else '3' if len(q) == 3 else '4-5' if len(q) <= 5 else '6+'
        c = r['cls'][i]; c = 'requirement' if c == 'requirement' else 'pacing' if c == 'pacing' else 'pool' if c in ('no preference', 'confused') else 'other'
        tab[(r['agent'], w, b)][c] += 1
        if len(q) >= 2: wpace[w][c] += 1
        if i == nq[-1]: lastw[r['agent']][b] += 1
for a in ('Curlew2', 'sasu_v8', 'train'):
    xs = qpr[a]; print(f"  {a}: messages to shopper per run mean {sum(xs)/len(xs):.2f}; last question width {dict(sorted(lastw[a].items()))}")
for w in sorted(wpace):
    n = sum(wpace[w].values()); print(f"  world {w}: stacked questions n={n}, pacing {wpace[w]['pacing']/n:.0%}, requirement {wpace[w]['requirement']/n:.0%}, other {wpace[w]['other']/n:.0%}")
    for a in ('Curlew2', 'sasu_v8'):
        for b in ('2', '3', '4-5', '6+'):
            c = tab[(a, w, b)]; n = sum(c.values())
            if n: print(f"      {a:8s} width {b:3s} n={n:4d} req {c['requirement']/n:4.0%} pacing {c['pacing']/n:4.0%} pool {c['pool']/n:4.0%} other {c['other']/n:4.0%}")
