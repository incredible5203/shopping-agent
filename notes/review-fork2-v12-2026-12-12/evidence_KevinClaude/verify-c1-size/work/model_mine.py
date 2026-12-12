"""INFERRED: the finding's first-question arithmetic redone (1) with its own inputs, (2) with this check's independent
inputs (table.out, slices.out, ranks_mine.out), (3) race 51 at the first message only; plus break-even pacing rates."""
def run(label, P1, cond2, s, a1, a2, p1, p2, pn):
    P2 = (1 - P1) * cond2; P0 = 1 - P1 - P2
    pd = P1 * s; now = P1 * a1 + P2 * a2; re = P1 * p1 * s; paced = P1 * p1 + P2 * p2 + P0 * pn
    print(f'{label:34s} P-D {pd:.3f}  source at once {now:.3f} (diff {now - pd:+.3f})  re-ask +{re:.3f}  paced share {paced:.3f}  '
          f'reveals per message {(now + re) / (1 + paced):.3f} vs P-D {pd:.3f}  break-even point-first non-answer {s - (s - 1) - P2 * a2 / P1 * -1 if False else 1 - s + P2 * a2 / P1:.3f}')
run('finding inputs, race 49', 0.365, 0.24, 1.00, 0.61, 0.66, 0.31, 0.13, 0.21)
run('finding inputs, race 50', 0.38, 0.30, 0.99, 0.92, 0.64, 0.08, 0.18, 0.10)
run('finding inputs, race 51', 0.35, 0.30, 0.97, 0.76, 0.71, 0.24, 0.01, 0.09)
run('independent inputs, race 49', 0.35, 0.17, 1.00, 0.63, 0.56, 0.37, 0.14, 0.20)
run('sasu_v8-own race 49 (P1 .29, a1 .63)', 0.29, 0.17, 1.00, 0.63, 0.56, 0.37, 0.14, 0.20)
run('independent inputs, race 50', 0.39, 0.22, 1.00, 0.90, 0.61, 0.09, 0.19, 0.10)
run('independent inputs, race 51', 0.31, 0.21, 1.00, 0.70, 0.74, 0.30, 0.01, 0.10)
run('independent, race 51 first message', 0.31, 0.21, 1.00, 0.63, 0.74, 0.37, 0.01, 0.21)
