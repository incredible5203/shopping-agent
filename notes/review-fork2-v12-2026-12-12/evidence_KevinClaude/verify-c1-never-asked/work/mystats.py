"""Independent small statistics (own implementation; no shared code with the finding's statlib)."""
import math, random

def binom_two_sided(k, n):
    """exact two-sided binomial p (p=0.5): sum of probabilities <= P(k)."""
    if n == 0:
        return 1.0
    pk = math.comb(n, k)
    tot = sum(math.comb(n, i) for i in range(n + 1) if math.comb(n, i) <= pk * (1 + 1e-12))
    return min(1.0, tot / 2 ** n)

def binom_one_sided_ge(k, n):
    return sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n if n else 1.0

def t_pdf(x, df):
    return math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi) * (1 + x * x / df) ** (-(df + 1) / 2)

def t_cdf(x, df, n=4000):
    # integrate density from 0 to |x| (Simpson), use symmetry
    a, b = 0.0, abs(x)
    if b == 0:
        return 0.5
    h = (b - a) / n
    s = t_pdf(a, df) + t_pdf(b, df)
    for i in range(1, n):
        s += (4 if i % 2 else 2) * t_pdf(a + i * h, df)
    area = s * h / 3
    return 0.5 + area if x > 0 else 0.5 - area

def t_quantile(p, df):
    lo, hi = -60.0, 60.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

def paired_t(xs):
    n = len(xs)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    se = sd / math.sqrt(n)
    q = t_quantile(0.975, n - 1)
    t = m / se if se else float('inf')
    p = 2 * (1 - t_cdf(abs(t), n - 1)) if se else 0.0
    return m, m - q * se, m + q * se, p

def sign(xs):
    pos = sum(1 for x in xs if x > 0); neg = sum(1 for x in xs if x < 0)
    return pos, neg, binom_two_sided(pos, pos + neg)

def perm_flip(xs, B=200000, seed=7):
    xs = [x for x in xs if x != 0]
    n = len(xs)
    if n == 0:
        return 1.0
    obs = abs(sum(xs))
    if n <= 22:
        c = 0
        for mask in range(2 ** n):
            s = 0
            for i, x in enumerate(xs):
                s += x if (mask >> i) & 1 else -x
            c += abs(s) >= obs - 1e-9
        return c / 2 ** n
    rng = random.Random(seed)
    c = 0
    for _ in range(B):
        s = sum(x if rng.random() < .5 else -x for x in xs)
        c += abs(s) >= obs - 1e-9
    return (c + 1) / (B + 1)

def fisher_2x2(a, b, c, d):
    """two-sided Fisher exact p for [[a,b],[c,d]]"""
    r1, r2, c1 = a + b, c + d, a + c
    n = r1 + r2
    def pr(x):
        return math.comb(r1, x) * math.comb(r2, c1 - x) / math.comb(n, c1)
    p0 = pr(a)
    lo, hi = max(0, c1 - r2), min(r1, c1)
    return min(1.0, sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 * (1 + 1e-9)))
