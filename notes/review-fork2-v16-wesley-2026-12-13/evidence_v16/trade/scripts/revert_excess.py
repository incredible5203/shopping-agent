"""Part 2: excess of reverted checkout-time cheaper swaps (the code-swap-then-model-revert signature), train vs
sasu_v8, races 50 (no D1), 51, 52; Fisher exact two-sided. Counts from out/race_swap_tables.out.
Usage: python3 -I -B revert_excess.py"""
import sys; sys.dont_write_bytecode = True
from math import comb
def fisher(a, b, c, d):
    n = a + b + c + d; r1 = a + b; c1 = a + c
    p0 = comb(r1, a) * comb(n - r1, c1 - a) / comb(n, c1)
    return round(sum(comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1) for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1)
                     if comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1) <= p0 + 1e-12), 4)
rows = {50: (1, 1), 51: (2, 1), 52: (8, 1)}
for r, (t, s) in rows.items():
    print(f'race {r}: reverted cheaper swap runs train {t}/180 sasu {s}/180 Fisher p {fisher(t, 180 - t, s, 180 - s)}')
t = rows[51][0] + rows[52][0]; s = rows[51][1] + rows[52][1]
print(f'races 51+52 (D1): train {t}/360 sasu {s}/360 Fisher p {fisher(t, 360 - t, s, 360 - s)}; excess about {t - s} runs over two races')
