"""Small pure-Python statistics (no numpy/scipy available)."""
import math, random

def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float('nan')

def sd(xs):
    xs = list(xs)
    if len(xs) < 2:
        return float('nan')
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))

def _betacf(a, b, x):
    MAXIT, EPS, FPMIN = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > FPMIN else FPMIN)
    h = d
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
        if abs(de - 1) < EPS:
            break
    return h

def betai(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1 - bt * _betacf(b, a, 1 - x) / b

def t_sf2(t, df):
    """two-sided p for Student t"""
    return betai(df / 2, 0.5, df / (df + t * t))

def t_quant(p, df):
    """upper quantile: t such that P(T>t)=1-p (p e.g. 0.975)"""
    lo, hi = 0.0, 50.0
    target = 2 * (1 - p)
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_sf2(mid, df) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

def t_ci(xs, level=0.95):
    xs = list(xs); n = len(xs)
    m, s = mean(xs), sd(xs)
    if n < 2 or s == 0:
        return m, m, m, float('nan')
    q = t_quant(0.5 + level / 2, n - 1)
    half = q * s / math.sqrt(n)
    tstat = m / (s / math.sqrt(n))
    return m, m - half, m + half, t_sf2(abs(tstat), n - 1)

def boot_ci(xs, B=20000, level=0.95, seed=1, stat=mean):
    rng = random.Random(seed)
    xs = list(xs); n = len(xs)
    vals = sorted(stat([xs[rng.randrange(n)] for _ in range(n)]) for _ in range(B))
    lo = vals[int((1 - level) / 2 * B)]
    hi = vals[int((1 + level) / 2 * B) - 1]
    return lo, hi

def sign_test(xs):
    pos = sum(1 for x in xs if x > 0); neg = sum(1 for x in xs if x < 0)
    n = pos + neg
    if n == 0:
        return pos, neg, 1.0
    k = min(pos, neg)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n * 2
    return pos, neg, min(1.0, p)

def signflip_p(xs, B=200000, seed=2):
    """two-sided sign-flip randomization test of mean 0 (exact if n<=20)"""
    xs = [x for x in xs if x != 0]
    n = len(xs)
    if n == 0:
        return 1.0
    obs = abs(sum(xs))
    if n <= 20:
        cnt = 0
        for mask in range(2 ** n):
            s = sum(x if (mask >> i) & 1 else -x for i, x in enumerate(xs))
            cnt += abs(s) >= obs - 1e-12
        return cnt / 2 ** n
    rng = random.Random(seed)
    cnt = 0
    for _ in range(B):
        s = sum(x if rng.random() < 0.5 else -x for x in xs)
        cnt += abs(s) >= obs - 1e-12
    return (cnt + 1) / (B + 1)

def wilcoxon_p(xs):
    """two-sided Wilcoxon signed-rank, normal approx with tie correction"""
    d = [x for x in xs if x != 0]
    n = len(d)
    if n == 0:
        return float('nan'), 1.0
    a = sorted((abs(x), i) for i, x in enumerate(d))
    ranks = [0] * n
    i = 0
    ties = 0
    while i < n:
        j = i
        while j + 1 < n and abs(a[j + 1][0] - a[i][0]) < 1e-12:
            j += 1
        r = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[a[k][1]] = r
        t = j - i + 1
        ties += t ** 3 - t
        i = j + 1
    wplus = sum(r for r, x in zip(ranks, d) if x > 0)
    mu = n * (n + 1) / 4
    var = n * (n + 1) * (2 * n + 1) / 24 - ties / 48
    z = (wplus - mu) / math.sqrt(var) if var > 0 else 0
    return wplus, math.erfc(abs(z) / math.sqrt(2))

def cmh(tables):
    """tables: list of (a,b,c,d) with a=exposed&event, b=exposed&no, c=unexposed&event, d=unexposed&no.
    returns CMH chi2 (no continuity), p, MH OR, MH risk difference (exposed - unexposed) and its variance (Sato/Greenland-Robins)."""
    num = den = 0.0; ex = var = 0.0
    R = S = 0.0
    rd_num = rd_w = 0.0
    # Greenland-Robins variance for RD
    P_sum = 0.0
    for a, b, c, d in tables:
        n1, n0 = a + b, c + d
        N = n1 + n0
        if n1 == 0 or n0 == 0 or N < 2:
            continue
        m1 = a + c; m0 = b + d
        ex += n1 * m1 / N
        var += n1 * n0 * m1 * m0 / (N * N * (N - 1))
        R += a * d / N; S += b * c / N
        w = n1 * n0 / N
        rd_num += (a / n1 - c / n0) * w
        rd_w += w
        P_sum += (a * b * n0 ** 3 + c * d * n1 ** 3) / (n1 * n0 * N * N)
    obs = sum(a for a, b, c, d in tables if (a + b) and (c + d) and (a + b + c + d) >= 2)
    chi2 = (obs - ex) ** 2 / var if var > 0 else 0.0
    p = math.erfc(math.sqrt(chi2 / 2))
    orr = R / S if S > 0 else float('inf')
    rd = rd_num / rd_w if rd_w else float('nan')
    rd_var = P_sum / rd_w ** 2 if rd_w else float('nan')
    return chi2, p, orr, rd, rd_var

def perm_within(groups_by_task, stat_fn, B=20000, seed=3):
    """groups_by_task: list of (values_A, values_B). Shuffle labels within task keeping sizes.
    stat_fn(list of (A,B)) -> float. two-sided p on |stat|."""
    rng = random.Random(seed)
    obs = stat_fn(groups_by_task)
    cnt = 0
    for _ in range(B):
        newg = []
        for A, Bv in groups_by_task:
            pool = list(A) + list(Bv)
            rng.shuffle(pool)
            newg.append((pool[:len(A)], pool[len(A):]))
        cnt += abs(stat_fn(newg)) >= abs(obs) - 1e-12
    return obs, (cnt + 1) / (B + 1)

def mh_rd(tables):
    """Mantel-Haenszel risk difference (exposed minus unexposed) with Sato's (1989) variance, which stays valid for
    sparse strata. tables: (a,b,c,d) per stratum."""
    num = w = Ps = Qs = 0.0
    for a, b, c, d in tables:
        n1, n0 = a + b, c + d
        N = n1 + n0
        if n1 == 0 or n0 == 0:
            continue
        num += (a * n0 - c * n1) / N
        w += n1 * n0 / N
    if w == 0:
        return float('nan'), float('nan')
    rd = num / w
    for a, b, c, d in tables:
        n1, n0 = a + b, c + d
        N = n1 + n0
        if n1 == 0 or n0 == 0:
            continue
        Ps += (n1 * n1 * c - n0 * n0 * a + n1 * n0 * (n0 - n1) / 2) / (N * N)
        Qs += (a * (n0 - c) + c * (n1 - a)) / (2 * N)
    var = (rd * Ps + Qs) / (w * w)
    return rd, var

def mh_rd_boot(tables, B=10000, seed=7):
    rng = random.Random(seed)
    n = len(tables)
    vals = []
    for _ in range(B):
        sample = [tables[rng.randrange(n)] for _ in range(n)]
        vals.append(mh_rd(sample)[0])
    vals.sort()
    return vals[int(0.025 * B)], vals[int(0.975 * B) - 1]
