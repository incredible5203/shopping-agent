# Conditional on identical listings opened before the first message: first-property agreement within vs cross.
import pickle, collections, sys, itertools, json
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-1')
from lanes import *
from a2_pairs import runs_by, pair_stats
from a4_reading import before_first
import random
def boot(vals_a, vals_b, n=4000, seed=3):
    # vals: {task: [0/1...]} ; difference of pooled means, bootstrap over tasks
    ts = sorted(set(vals_a) | set(vals_b)); rng = random.Random(seed); ds = []
    def pooled(sample, vals):
        s = n_ = 0
        for t in sample:
            v = vals.get(t, []); s += sum(v); n_ += len(v)
        return s / n_ if n_ else float('nan')
    obs = pooled(ts, vals_a) - pooled(ts, vals_b)
    for _ in range(n):
        smp = [rng.choice(ts) for _ in ts]
        a, b = pooled(smp, vals_a), pooled(smp, vals_b)
        if a == a and b == b: ds.append(a - b)
    ds.sort()
    return obs, ds[int(0.025 * len(ds))], ds[int(0.975 * len(ds))]
for name in ('r50', 'r51'):
    runs = pickle.load(open(f'{D}/{name}.pkl', 'rb'))
    sh = pickle.load(open(f'{D}/{name}_shape.pkl', 'rb'))
    by = runs_by(runs, name)
    print('=' * 10, name)
    for w in ('several', 'one'):
        res = collections.defaultdict(lambda: collections.defaultdict(list))
        fm = collections.defaultdict(lambda: collections.defaultdict(list))
        for t, d in by.items():
            if sh.get(t) != w: continue
            for x, y in itertools.combinations(sorted(d), 2):
                if not {x[0], y[0]} <= {'sasu_v8', 'train'}: continue
                kind = 'x' if x[0] != y[0] else 'same:' + x[0]
                a = set(before_first(d[x])[0]); b = set(before_first(d[y])[0])
                if not (a and b and a == b): continue
                items, f = pair_stats(d[x], d[y])
                res[kind][t] += items
                if f: fm[kind][t].append(f[1])
        for k in sorted(res):
            n = sum(len(v) for v in res[k].values()); s = sum(sum(v) for v in res[k].values())
            nf = sum(len(v) for v in fm[k].values()); sf = sum(sum(v) for v in fm[k].values())
            print(f'  {w:8s} identical reading  {k:14s} tasks {len(res[k]):3d} items {n:4d} same first {s/max(1,n):6.1%} | first msg pairs {nf:3d} same first prop {sf/max(1,nf):6.1%}')
        if 'x' in res and 'same:sasu_v8' in res:
            o, lo, hi = boot(res['same:sasu_v8'], res['x'])
            print(f'  {w:8s} identical reading: within-sasu minus cross (items) {o:+.3f} [{lo:+.3f}, {hi:+.3f}]')
