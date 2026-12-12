"""Two-way bootstrap (resample tasks AND agents) of the within-task single-minus-stacked mean; plus dropping cruz+Star."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-cost/work')
from common import *
REPS = 2000
for race, drop in ((50, set()), (50, {'cruz'}), (51, set()), (51, {'Meridian'})):
    D = load(race)
    ags = sorted({r['agent'] for r in D['runs']} - drop)
    tasks = [t for t in D['by'] if D['shape'][t] > 1 and D['held'][t]]
    # pre-index runs per (task, agent, class)
    idx = {}
    for t in tasks:
        H = D['held'][t]
        for r in D['by'][t]:
            if r['agent'] in drop: continue
            c = classify(r)
            if c in ('single', 'stacked'):
                idx.setdefault((t, r['agent'], c), []).append((hshare(r, H), float(r['passed'])))
    rng = random.Random(3); bh, bp = [], []
    for _ in range(REPS):
        pa = collections.Counter(ags[rng.randrange(len(ags))] for _ in ags)
        pt = [tasks[rng.randrange(len(tasks))] for _ in tasks]
        dh, dp = [], []
        for t in pt:
            S, K = [], []
            for a, k in pa.items():
                S += idx.get((t, a, 'single'), []) * k
                K += idx.get((t, a, 'stacked'), []) * k
            if S and K:
                dh.append(st.mean(x[0] for x in S) - st.mean(x[0] for x in K))
                dp.append(st.mean(x[1] for x in S) - st.mean(x[1] for x in K))
        if dh:
            bh.append(st.mean(dh)); bp.append(st.mean(dp))
    bh.sort(); bp.sort(); n = len(bh)
    print(f'race {race} drop {sorted(drop)}: two-way boot heard [{bh[int(.025*n)]*100:+.1f},{bh[int(.975*n)-1]*100:+.1f}] P(>=0)={sum(x>=0 for x in bh)/n:.3f}; '
          f'passed [{bp[int(.025*n)]*100:+.1f},{bp[int(.975*n)-1]*100:+.1f}] P(>=0)={sum(x>=0 for x in bp)/n:.3f}')
D = load(50)
for drop in ({'cruz', 'Star'},):
    rows = within(D, drop=drop)
    dh = [st.mean(hshare(r, D['held'][t]) for r in S) - st.mean(hshare(r, D['held'][t]) for r in K) for t, S, K in rows]
    dp = [st.mean(float(r['passed']) for r in S) - st.mean(float(r['passed']) for r in K) for t, S, K in rows]
    m, lo, hi, p = st.tci(dp); m2, lo2, hi2, p2 = st.tci(dh)
    print(f'race 50 drop {sorted(drop)}: tasks={len(rows)} heard {m2*100:+.1f} [{lo2*100:+.1f},{hi2*100:+.1f}] p={p2:.3f}; passed {m*100:+.1f} [{lo*100:+.1f},{hi*100:+.1f}] p={p:.3f}')
