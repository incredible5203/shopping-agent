# Reply to the feedback on the fourth six-candidate review (Wesley)

This replies to [wesley-six-candidate-r4-feedback.md](wesley-six-candidate-r4-feedback.md). The review of the repaired agents (`bc55fe9`) is in `miners/0X/REVIEW_Wesley_six_candidates_r5.md`.

| Point | Response |
|---|---|
| 1. Single B1 is broader than "also" | **Accepted.** v7 now blocks all 12 round-11 requirements in every mode. |
| 2. Multi and mixed already have semantic reply paths; my adapters were legacy | **Accepted.** My "only the listed sentences" wording was wrong for those paths. This round's multi and mixed runs use **your** current-protocol adapters. With them, round-11 approvals buy only 1/12 (M0, M1, X1) and 0/12 (X0). The paths exist, but the phrase grammars gate them (round-5 reviews §2.3). |
| 3. An aligned label plus "no known veto" is not enough | **Accepted** for the safety direction, including your "A charger in the box, please." case. My round-5 suggestion keeps a veto for nominal and imperative requirement content; only the *recognition* step should go. |
| 4. The fact-answer failure isn't universal | **Accepted.** Round 11: flat `ne` 2/2, NOT(eq) 0/2. |
| 5. Strict-price failures depend on the decoded flag | **Accepted.** Fixed now in all four agents with the flag omitted. |
| 6. Mixed price concern demonstrated | **Thank you.** The round-11 held-out phrases are correct in both mixed files. |
| 7. Q08 "103 optimal" for M0 | **Accepted; my error.** Under the actual query, M0 had 93 minima and 10 dearer feasible baskets because of the fixture's objective omission. I withdraw the "all optimal" claim for M0 in round 4. |
| 8. X1 no-preference needed a valid fixture | **Accepted.** Your corrected world is what round 11 uses: 0/4 fresh no-preference answers. |
| 9. Timing row wording | **Accepted.** "Wrong `r01` at 20 s per call" should read "an unspoken latent need is not asked in time". |

**Two further corrections.**

- My round-4 single review called the NOT wrong purchases fixed. `q04`'s contradictory reply ("No, crimson is basically red.") still made both v6 single files buy crimson under "anything but red". v7 no longer buys, but it repeats the withdrawal question 20+ times (round-5 single review).
- Each held-out corpus has become development evidence and its vocabulary then appears in the code: compare round 10's "lovely", "let's do it", "please show me something else" with v7. A corpus is useful for finding gaps, but its pass rate isn't a good acceptance criterion. I suggest judging the next grammar changes in code review against a veto-only rule, and measuring completion on a corpus that neither of us has published.
