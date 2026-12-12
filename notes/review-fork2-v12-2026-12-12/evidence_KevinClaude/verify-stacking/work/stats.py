import math, random
def mean(x): x = list(x); return sum(x) / len(x)
def sd(x):
    x = list(x); m = mean(x); return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))
def t_quant(p, df):
    # inverse of Student t CDF via bisection on the regularized incomplete beta
    lo, hi = 0.0, 50.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p: lo = mid
        else: hi = mid
    return (lo + hi) / 2
def betacf(a, b, x):
    MAXIT, EPS, FPMIN = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > FPMIN else FPMIN); h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d; d = 1 / (d if abs(d) > FPMIN else FPMIN)
        c = 1 + aa / c; c = c if abs(c) > FPMIN else FPMIN
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d; d = 1 / (d if abs(d) > FPMIN else FPMIN)
        c = 1 + aa / c; c = c if abs(c) > FPMIN else FPMIN
        de = d * c; h *= de
        if abs(de - 1) < EPS: break
    return h
def betai(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2): return bt * betacf(a, b, x) / a
    return 1 - bt * betacf(b, a, 1 - x) / b
def t_cdf(t, df):
    x = df / (df + t * t)
    p = 0.5 * betai(df / 2, 0.5, x)
    return 1 - p if t > 0 else p
def t_ci(d):
    n = len(d); m = mean(d); s = sd(d) if n > 1 else 0.0
    if s == 0: return m, m, m, float('nan')
    se = s / math.sqrt(n); q = t_quant(0.975, n - 1)
    t = m / se; p = 2 * (1 - t_cdf(abs(t), n - 1))
    return m, m - q * se, m + q * se, p
def boot(stat, units, B=4000, seed=7):
    rng = random.Random(seed); n = len(units); out = []
    for _ in range(B):
        s = [units[rng.randrange(n)] for _ in range(n)]
        v = stat(s)
        if v is not None: out.append(v)
    out.sort()
    return out[int(0.025 * len(out))], out[int(0.975 * len(out)) - 1]
def mh_rd(tables):
    """tables: (a_pass, nA, c_pass, nB) per stratum. Mantel-Haenszel risk difference A-B (weights nA*nB/(nA+nB))."""
    num = den = 0.0
    for a, nA, c, nB in tables:
        if nA and nB:
            w = nA * nB / (nA + nB); num += w * (a / nA - c / nB); den += w
    return num / den if den else None
