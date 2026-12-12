"""Is race 49's single-minus-stacked difference consistent with races 50/51 (Cochran's Q on task-level means)?"""
import math, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-race49/work')
import verify as V
import stats as st

def se_of(xs):
    m = st.mean(xs); n = len(xs)
    return m, math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) / math.sqrt(n)

def per_task(race, single, stacked, keep):
    runs, by, shape, held = V.prep(race)
    dh, dp = [], []
    for t, g in by.items():
        if shape[t] <= 1 or not held[t]:
            continue
        H = held[t]
        S = [r for r in g if keep(r) and single(r)]
        K = [r for r in g if keep(r) and stacked(r)]
        if S and K:
            dh.append(st.mean(len(r['heard'] & H) / len(H) for r in S) - st.mean(len(r['heard'] & H) / len(H) for r in K))
            dp.append(st.mean(r['passed'] for r in S) - st.mean(r['passed'] for r in K))
    return dh, dp

def chi2_sf(x, k):
    # survival of chi-square with k dof via series for regularized gamma
    a = k / 2; x2 = x / 2
    s = term = 1 / a
    for n in range(1, 500):
        term *= x2 / (a + n); s += term
    return 1 - math.exp(-x2 + a * math.log(x2) - math.lgamma(a)) * s

schemes = {
    'width-share (plan), all agents': (lambda r: V.width_class(r) == 'single', lambda r: V.width_class(r) == 'stacked', lambda r: True),
    'first question, all agents': (lambda r: V.first_width(r) == 1, lambda r: V.first_width(r) >= 2, lambda r: True),
    'first question, without cruz': (lambda r: V.first_width(r) == 1, lambda r: V.first_width(r) >= 2, lambda r: r['agent'] != 'cruz'),
}
for name, (s, k, keep) in schemes.items():
    res = {race: per_task(race, s, k, keep) for race in (49, 50, 51)}
    for j, label in ((0, 'heard'), (1, 'passed')):
        est = {race: se_of(res[race][j]) for race in res}
        w = {race: 1 / est[race][1] ** 2 for race in est}
        pooled = sum(w[r] * est[r][0] for r in est) / sum(w.values())
        Q = sum(w[r] * (est[r][0] - pooled) ** 2 for r in est)
        p50_51 = {r: est[r] for r in (50, 51)}
        w2 = {r: 1 / p50_51[r][1] ** 2 for r in p50_51}
        pooled2 = sum(w2[r] * p50_51[r][0] for r in p50_51) / sum(w2.values())
        se2 = math.sqrt(1 / sum(w2.values()))
        z = (est[49][0] - pooled2) / math.sqrt(est[49][1] ** 2 + se2 ** 2)
        print(f'{name:32s} {label:6s} ' + '  '.join(f'r{r} {100*est[r][0]:+5.1f}±{100*est[r][1]:4.1f}' for r in est) +
              f'  | Q={Q:.2f} p={chi2_sf(Q, 2):.3f} | r49 vs pooled 50+51 ({100*pooled2:+.1f}): z={z:+.2f} p={math.erfc(abs(z)/math.sqrt(2)):.3f}')
