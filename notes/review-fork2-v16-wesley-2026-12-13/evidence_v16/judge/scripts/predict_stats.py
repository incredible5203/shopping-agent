"""Poisson tails behind the v16 endgame predictions (rates per 180 runs from endgame_null.out and late_swaps.out)."""
import math


def pois_le(k, lam):
    return sum(math.exp(-lam) * lam ** i / math.factorial(i) for i in range(k + 1))


rates = {
    'E-1 field (races 50-52 pooled, 16/10440)': 180 * 16 / 10440,
    'E-1 train shape 2 only (2/540)': 180 * 2 / 540,
    'E-2 field (8/10440)': 180 * 8 / 10440,
    'E-2 train shape 2 only (1/540)': 180 * 1 / 540,
    'E-3 frozen field (91/10440)': 180 * 91 / 10440,
    'E-3 frozen train without D1 signature (v0 r50 3, v8 r51 1, v13 r52 2 of 4) (6/540)': 180 * 6 / 540,
    'RC field pooled (24/10440)': 180 * 24 / 10440,
    'RC field race 52 (20/3960)': 180 * 20 / 3960,
    'RC v13 race 52 (5)': 5.0,
}
for name, lam in rates.items():
    print(f'{name}: lambda {lam:.2f} per 180 runs; P(X<=0) {pois_le(0, lam):.3f}, P(X<=1) {pois_le(1, lam):.3f}, '
          f'P(X<=2) {pois_le(2, lam):.3f}, P(X>=3) {1 - pois_le(2, lam):.3f}, P(X>=4) {1 - pois_le(3, lam):.3f}, '
          f'P(X<=5) {pois_le(5, lam):.3f}, P(X>=6) {1 - pois_le(5, lam):.3f}')
