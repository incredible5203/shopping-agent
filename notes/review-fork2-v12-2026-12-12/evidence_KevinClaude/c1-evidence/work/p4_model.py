"""INFERRED arithmetic from MEASURED inputs: the first question about an item that holds a held-back property, P-D
(one label) against the source rule (two labels; after a pacing reply the first label alone, one message later).
Inputs (p4_two_subjects.out, item-matched, width 2; p4_ranks.out): reply rates per race, the share of fork_2's first
labels that are the point (train: race 50 0.38, race 51 0.35; race 49 has no train run, the mean 0.365 is used), and the
share of second labels that are the point when the first is not (sasu_v8's width-2 first questions: 0.24, 0.30, 0.30)."""
RATES = {  # single+point answered, stack-2 point-first answered / paced, point-second answered / paced, no-point stack paced
    49: dict(s=1.00, a1=0.61, p1=0.31, a2=0.66, p2=0.13, pn=0.21),
    50: dict(s=0.99, a1=0.92, p1=0.08, a2=0.64, p2=0.18, pn=0.10),
    51: dict(s=0.97, a1=0.76, p1=0.24, a2=0.71, p2=0.01, pn=0.09),
}
RANK1 = {49: 0.365, 50: 0.38, 51: 0.35}
COND2 = {49: 0.24, 50: 0.30, 51: 0.30}
for race, r in RATES.items():
    P1 = RANK1[race]; P2 = (1 - P1) * COND2[race]; P0 = 1 - P1 - P2
    pd = P1 * r['s']
    src_now = P1 * r['a1'] + P2 * r['a2']
    src_reask = P1 * r['p1'] * r['s']            # recovered one message later (single mode from then on)
    paced = P1 * r['p1'] + P2 * r['p2'] + P0 * r['pn']
    print(f'race {race}: P(point first)={P1:.2f} P(point second)={P2:.2f} | P-D reveal {pd:.3f} | source rule: at once {src_now:.3f} '
          f'(diff {src_now - pd:+.3f}), +{src_reask:.3f} on the re-ask; paced (a message spent, then single mode) {paced:.3f} per first question')
