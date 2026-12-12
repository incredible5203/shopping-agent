"""Sensitivity: leave-one-agent-out; single group restricted to one agent; agent-task units; agent-cluster bootstrap;
pooled races 50+51 (inverse-variance on task-level means)."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-cost/work')
from common import *

def task_diffs(D, rows, unit='run'):
    dh, dp = [], []
    for t, S, K in rows:
        H = D['held'][t]
        if unit == 'run':
            fS = lambda f: st.mean(f(r) for r in S); fK = lambda f: st.mean(f(r) for r in K)
        else:
            def coll(rs, f):
                acc = collections.defaultdict(list)
                for r in rs: acc[r['agent']].append(f(r))
                return st.mean(st.mean(v) for v in acc.values())
            fS = lambda f: coll(S, f); fK = lambda f: coll(K, f)
        dh.append(fS(lambda r: hshare(r, H)) - fK(lambda r: hshare(r, H)))
        dp.append(fS(lambda r: float(r['passed'])) - fK(lambda r: float(r['passed'])))
    return dh, dp

def line(xs):
    m, lo, hi, p = st.tci(xs)
    return f'{m*100:+6.1f} [{lo*100:+.1f},{hi*100:+.1f}] p={p:.3f}'

pooled = {}
for race in (50, 51):
    D = load(race)
    agents = sorted({r['agent'] for r in D['runs']})
    print(f'== race {race}: leave-one-agent-out (run units, task-level t)')
    for a in [None] + agents:
        rows = within(D, drop={a} if a else set())
        dh, dp = task_diffs(D, rows)
        print(f'   drop {str(a):20s} tasks={len(rows):2d}  heard {line(dh)}   passed {line(dp)}')
    outl = {50: 'cruz', 51: 'Meridian'}[race]
    for drop in (set(), {outl}):
        rows = within(D, drop=drop)
        dh, dp = task_diffs(D, rows, unit='agent-task')
        print(f'   agent-task units, drop {sorted(drop)}: heard {line(dh)}  passed {line(dp)}')
    print('   single group = one agent only (stacked group = every stacked run):')
    for a in {50: ['train', 'Star', 'cruz'], 51: ['train', 'Star', 'Meridian']}[race]:
        rows = []
        for t, S, K in within(D):
            S2 = [r for r in S if r['agent'] == a]
            if S2: rows.append((t, S2, K))
        dh, dp = task_diffs(D, rows)
        print(f'      {a:10s} tasks={len(rows)}  heard {line(dh)}  passed {line(dp)}')
    # without any of the three big single agents: is there still an effect from other agents' single runs?
    big = {50: {'train', 'Star', 'cruz'}, 51: {'train', 'Star', 'Meridian'}}[race]
    rows = within(D, drop=big)
    dh, dp = task_diffs(D, rows)
    print(f'   without {sorted(big)} (single runs of mostly-stacked agents only): tasks={len(rows)} heard {line(dh)}  passed {line(dp)}')
    # agent-cluster bootstrap: resample agents with replacement, recompute task-level mean difference
    rng = random.Random(5)
    for drop in (set(), {outl}):
        ags = [a for a in agents if a not in drop]
        bh, bp = [], []
        for _ in range(2000):
            pick = collections.Counter(ags[rng.randrange(len(ags))] for _ in ags)
            dh, dp = [], []
            for t, g in D['by'].items():
                if D['shape'][t] <= 1 or not D['held'][t]:
                    continue
                H = D['held'][t]; S, K = [], []
                for r in g:
                    k = pick.get(r['agent'], 0)
                    if not k: continue
                    c = classify(r)
                    if c == 'single': S += [r] * k
                    elif c == 'stacked': K += [r] * k
                if S and K:
                    dh.append(st.mean(hshare(r, H) for r in S) - st.mean(hshare(r, H) for r in K))
                    dp.append(st.mean(float(r['passed']) for r in S) - st.mean(float(r['passed']) for r in K))
            if dh:
                bh.append(st.mean(dh)); bp.append(st.mean(dp))
        bh.sort(); bp.sort(); n = len(bh)
        print(f'   agent-cluster bootstrap, drop {sorted(drop)} ({n} reps): heard [{bh[int(.025*n)]*100:+.1f},{bh[int(.975*n)-1]*100:+.1f}] P(>=0)={sum(x>=0 for x in bh)/n:.3f}; '
              f'passed [{bp[int(.025*n)]*100:+.1f},{bp[int(.975*n)-1]*100:+.1f}] P(>=0)={sum(x>=0 for x in bp)/n:.3f}')
    for drop in (set(), {outl}):
        dh, dp = task_diffs(D, within(D, drop=drop))
        pooled.setdefault(tuple(sorted(drop)) and 'drop' or 'all', []).append((dh, dp))

print('== pooled races 50+51 (inverse-variance of task-level means)')
for k, lst in pooled.items():
    for j, name in ((0, 'heard'), (1, 'passed')):
        num = den = 0.0
        for pair in lst:
            xs = pair[j]; m = st.mean(xs); v = sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs)
            num += m / v; den += 1 / v
        m = num / den; se = math.sqrt(1 / den)
        print(f'   {k:4s} {name:6s}: {m*100:+.1f} [{(m-1.96*se)*100:+.1f},{(m+1.96*se)*100:+.1f}] p={math.erfc(abs(m/se)/math.sqrt(2)):.3f}')
