"""One-sided Fisher exact p (greater) for a 2x2 table, by the hypergeometric tail."""
from math import comb
def p_greater(a, n1, b, n2):
    k = a + b; N = n1 + n2
    return sum(comb(n1, x) * comb(n2, k - x) for x in range(a, min(n1, k) + 1)) / comb(N, k)
for label, a, n1, b, n2 in [('race52 add/drop-then-return: train vs sasu_v8', 4, 180, 0, 180),
                            ('race52 add/drop-then-return: train vs field', 4, 180, 3, 3780),
                            ('race52 E-3 frozen: train vs sasu_v8', 4, 180, 1, 180),
                            ('race52 E-3 frozen: train vs field', 4, 180, 29, 3780),
                            ('race52 E-1: train vs field', 4, 180, 4, 3780)]:
    print(f'{label}: {a}/{n1} vs {b}/{n2}, one-sided p = {p_greater(a, n1, b, n2):.4f}')
