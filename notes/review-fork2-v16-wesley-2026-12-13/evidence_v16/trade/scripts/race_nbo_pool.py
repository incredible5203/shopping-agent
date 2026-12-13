"""Pooled races 51+52 (train with D1) on cheapest-pattern tasks: train vs sasu nbo and pass, with Fisher's exact
test (two-sided, hypergeometric), and the difference-in-differences against race 50 (train v0 without D1).
Numbers are copied from out/race_nbo.out. Usage: python3 -I -B race_nbo_pool.py"""
import sys; sys.dont_write_bytecode = True
from math import comb, sqrt
def fisher(a, b, c, d):
    n = a + b + c + d; r1 = a + b; c1 = a + c
    p0 = comb(r1, a) * comb(n - r1, c1 - a) / comb(n, c1)
    tot = 0.0
    for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1):
        p = comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1)
        if p <= p0 + 1e-12:
            tot += p
    return round(tot, 3)
T = {50: (6, 3, 12), 51: (3, 4, 22), 52: (7, 15, 32)}   # train (nbo, pass, n)
S = {50: (6, 5, 12), 51: (6, 6, 22), 52: (10, 13, 32)}  # sasu
for name, races in (('51+52 (D1)', (51, 52)), ('50 (no D1)', (50,))):
    tn = sum(T[r][0] for r in races); tp = sum(T[r][1] for r in races); n1 = sum(T[r][2] for r in races)
    sn = sum(S[r][0] for r in races); sp = sum(S[r][1] for r in races); n2 = sum(S[r][2] for r in races)
    d = tn / n1 - sn / n2; se = sqrt(tn / n1 * (1 - tn / n1) / n1 + sn / n2 * (1 - sn / n2) / n2)
    dp = tp / n1 - sp / n2; sep = sqrt(tp / n1 * (1 - tp / n1) / n1 + sp / n2 * (1 - sp / n2) / n2)
    print(f'{name}: train nbo {tn}/{n1}, sasu nbo {sn}/{n2}, diff {d:+.3f} (95% {d-1.96*se:+.3f}..{d+1.96*se:+.3f}), Fisher p {fisher(tn, n1-tn, sn, n2-sn)}'
          f' | pass train {tp}/{n1}, sasu {sp}/{n2}, diff {dp:+.3f} (95% {dp-1.96*sep:+.3f}..{dp+1.96*sep:+.3f}), Fisher p {fisher(tp, n1-tp, sp, n2-sp)}')
