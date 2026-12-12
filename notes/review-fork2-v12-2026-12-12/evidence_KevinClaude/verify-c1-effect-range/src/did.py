"""Own family-minus-train per-task differences by shape, with Welch CI; per validator for race 51."""
import pickle, collections, sys, math
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-effect-range/src')
from mh import prep
def mean(x): return sum(x) / len(x)
def var(x):
    m = mean(x); return sum((v - m) ** 2 for v in x) / (len(x) - 1)
def tq(df):
    # 97.5% t quantile via bisection on the regularized incomplete beta (simple numeric)
    import math
    def tcdf(t, v):
        x = v / (v + t * t)
        # incomplete beta via continued fraction
        a, b = v / 2, 0.5
        def betacf(a, b, x):
            MAXIT, EPS, FPMIN = 200, 3e-14, 1e-300
            qab, qap, qam = a + b, a + 1, a - 1
            c, d = 1.0, 1 - qab * x / qap
            d = 1 / (d if abs(d) > FPMIN else FPMIN); h = d
            for m in range(1, MAXIT + 1):
                m2 = 2 * m
                aa = m * (b - m) * x / ((qam + m2) * (a + m2))
                d = 1 + aa * d; d = 1 / (d if abs(d) > FPMIN else FPMIN)
                c = 1 + aa / c; c = c if abs(c) > FPMIN else FPMIN; h *= d * c
                aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
                d = 1 + aa * d; d = 1 / (d if abs(d) > FPMIN else FPMIN)
                c = 1 + aa / c; c = c if abs(c) > FPMIN else FPMIN
                de = d * c; h *= de
                if abs(de - 1) < EPS: break
            return h
        bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
        ib = bt * betacf(a, b, x) / a if x < (a + 1) / (a + b + 2) else 1 - bt * betacf(b, a, 1 - x) / b
        return 1 - 0.5 * ib if t > 0 else 0.5 * ib
    lo, hi = 0.0, 20.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if tcdf(mid, df) < 0.975: lo = mid
        else: hi = mid
    return (lo + hi) / 2
for race in (50, 51):
    runs, sh, held, by = prep(race)
    fs = collections.defaultdict(lambda: [0, 0])
    for r in runs:
        if sh[r['task']] > 1 and r['fw']:
            fs[r['agent']][0] += 1; fs[r['agent']][1] += r['fw'] == 1
    fam = {a for a, (n, k) in fs.items() if k / n <= 0.05}
    print(f'== race {race}: family ({len(fam)}): {sorted(fam)}')
    specs = [('all', '', '')]
    if race == 51:
        specs += [('Crucible', '5CAQ', '5CAQ'), ('outage: family all vs train 5E2L', '', '5E2L')]
    for label, vf, vt in specs:
        out = {'sev': [], 'one': []}
        for t, g in by.items():
            A = [r for r in g if r['agent'] in fam and r['validator'].startswith(vf)]
            B = [r for r in g if r['agent'] == 'train' and r['validator'].startswith(vt)]
            if A and B:
                out['sev' if sh[t] > 1 else 'one'].append(mean([r['passed'] for r in A]) - mean([r['passed'] for r in B]))
        s, o = out['sev'], out['one']
        vs, vo = var(s) / len(s), var(o) / len(o); se = math.sqrt(vs + vo)
        df = (vs + vo) ** 2 / (vs ** 2 / (len(s) - 1) + vo ** 2 / (len(o) - 1)); q = tq(df)
        dd = mean(s) - mean(o)
        print(f'   {label:34s}: family-train several {mean(s)*100:+.1f} pts ({len(s)} tasks), one-item {mean(o)*100:+.1f} pts ({len(o)} tasks); DiD {dd*100:+.1f} [{(dd-q*se)*100:+.1f},{(dd+q*se)*100:+.1f}]')
