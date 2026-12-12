"""Own statistics (no numpy/scipy): Student t via incomplete beta, exact sign test, Wilcoxon (normal approx),
percentile bootstrap, Mantel-Haenszel risk difference (Greenland-Robins/Sato variance), CMH chi-square."""
import math, random

def betacf(a, b, x):
    MAXIT, EPS, FPMIN = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > FPMIN else FPMIN); h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d; d = d if abs(d) > FPMIN else FPMIN
        c = 1 + aa / c; c = c if abs(c) > FPMIN else FPMIN
        d = 1 / d; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d; d = d if abs(d) > FPMIN else FPMIN
        c = 1 + aa / c; c = c if abs(c) > FPMIN else FPMIN
        d = 1 / d; de = d * c; h *= de
        if abs(de - 1) < EPS: break
    return h

def betai(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * betacf(a, b, x) / a
    return 1 - bt * betacf(b, a, 1 - x) / b

def t_two_sided_p(t, df):
    return betai(df / 2, 0.5, df / (df + t * t))

def t_quant(df, q=0.975):
    lo, hi = 0.0, 50.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if 1 - t_two_sided_p(mid, df) / 2 < q: lo = mid
        else: hi = mid
    return (lo + hi) / 2

def mean(xs):
    xs = list(xs); return sum(xs) / len(xs)

def tci(xs):
    n = len(xs); m = mean(xs)
    if n < 2: return m, float('nan'), float('nan'), float('nan')
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)); se = sd / math.sqrt(n)
    if se == 0: return m, m, m, (1.0 if m == 0 else 0.0)
    tq = t_quant(n - 1)
    return m, m - tq * se, m + tq * se, t_two_sided_p(m / se, n - 1)

def sign_test(xs):
    pos = sum(1 for x in xs if x > 0); neg = sum(1 for x in xs if x < 0); n = pos + neg
    if n == 0: return pos, neg, 1.0
    k = min(pos, neg)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n * 2
    return pos, neg, min(1.0, p)

def wilcoxon(xs):
    d = [x for x in xs if x != 0]; n = len(d)
    if n == 0: return 1.0
    order = sorted(range(n), key=lambda i: abs(d[i]))
    ranks = [0.0] * n; i = 0; ties = 0.0
    while i < n:
        j = i
        while j + 1 < n and abs(d[order[j + 1]]) == abs(d[order[i]]): j += 1
        r = (i + j) / 2 + 1
        for k in range(i, j + 1): ranks[order[k]] = r
        t = j - i + 1; ties += t ** 3 - t; i = j + 1
    wp = sum(r for r, x in zip(ranks, d) if x > 0)
    mu = n * (n + 1) / 4; var = n * (n + 1) * (2 * n + 1) / 24 - ties / 48
    z = (wp - mu) / math.sqrt(var) if var > 0 else 0
    return math.erfc(abs(z) / math.sqrt(2))

def boot_mean(xs, reps=20000, seed=7):
    rng = random.Random(seed); n = len(xs); ms = []
    for _ in range(reps):
        ms.append(sum(xs[rng.randrange(n)] for _ in range(n)) / n)
    ms.sort(); return ms[int(0.025 * reps)], ms[int(0.975 * reps) - 1]

def mh_rd(tables):
    """tables: (a=single pass, n1=single runs, c=stacked pass, n0=stacked runs). Returns RD and Greenland-Robins var."""
    num = sum((a * n0 - c * n1) / (n1 + n0) for a, n1, c, n0 in tables)
    W = sum(n1 * n0 / (n1 + n0) for a, n1, c, n0 in tables)
    rd = num / W
    # Sato (1989) variance estimator
    P = sum((n1 ** 2 * c - n0 ** 2 * a + n1 * n0 * (n0 - n1) / 2) / (n1 + n0) ** 2 for a, n1, c, n0 in tables)
    Q = sum((a * (n0 - c) + c * (n1 - a)) / (2 * (n1 + n0)) for a, n1, c, n0 in tables)
    var = (rd * P + Q) / W ** 2
    return rd, var

def cmh(tables):
    num = 0.0; var = 0.0
    for a, n1, c, n0 in tables:
        N = n1 + n0; m1 = a + c; m0 = N - m1
        if N < 2: continue
        num += a - n1 * m1 / N
        var += n1 * n0 * m1 * m0 / (N * N * (N - 1))
    chi2 = (abs(num) - 0.0) ** 2 / var if var > 0 else 0.0
    return chi2, math.erfc(math.sqrt(chi2) / math.sqrt(2))
