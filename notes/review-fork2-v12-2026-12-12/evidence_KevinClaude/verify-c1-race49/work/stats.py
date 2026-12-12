"""Independent small statistics (written for this verification; not the reviewer's statlib)."""
import math
import random


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def t_pdf(x, df):
    return math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi) * (1 + x * x / df) ** (-(df + 1) / 2)


def t_cdf(x, df, n=20000):
    """P(T <= x) by Simpson integration from 0 (symmetry)."""
    if x == 0:
        return 0.5
    a, b = 0.0, abs(x)
    h = (b - a) / n
    s = t_pdf(a, df) + t_pdf(b, df)
    for i in range(1, n):
        s += (4 if i % 2 else 2) * t_pdf(a + i * h, df)
    area = s * h / 3
    return 0.5 + area if x > 0 else 0.5 - area


def t_q975(df):
    lo, hi = 1.0, 10.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if t_cdf(mid, df, 4000) < 0.975:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def t_interval(xs):
    xs = list(xs)
    n = len(xs)
    m = mean(xs)
    s = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    q = t_q975(n - 1)
    se = s / math.sqrt(n)
    t = m / se
    p = 2 * (1 - t_cdf(abs(t), n - 1, 4000))
    return m, m - q * se, m + q * se, p


def sign_test(xs):
    pos = sum(x > 0 for x in xs)
    neg = sum(x < 0 for x in xs)
    n = pos + neg
    k = min(pos, neg)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
    return pos, neg, p


def mh_rd(tables):
    """tables: (pass_exposed, n_exposed, pass_unexposed, n_unexposed). MH risk difference exposed - unexposed."""
    num = den = 0.0
    for a, n1, c, n0 in tables:
        if n1 == 0 or n0 == 0:
            continue
        w = n1 * n0 / (n1 + n0)
        num += w * (a / n1 - c / n0)
        den += w
    return num / den


def boot(fn, units, B=10000, seed=7):
    rng = random.Random(seed)
    n = len(units)
    vals = sorted(fn([units[rng.randrange(n)] for _ in range(n)]) for _ in range(B))
    return vals[int(0.025 * B)], vals[int(0.975 * B) - 1]
