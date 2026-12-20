# Independent checks for fork_2 v81

20 December 2026 in Berlin · [Build record](../../build-log-agent-v81-Codex.md) · [Decision](../../update-plan-agent-v81-Codex-2026-12-20.md) · [Protocol](protocol-Codex.md) · [Validation](validation-Codex.json) · [Visit records](holdouts-Codex.json.xz)

## Scope and reproducibility

The [installer](implement-Codex.py) pins the 34 inputs at decision commit `b1550a79b7f9b547171401502349052a9243c19b`. It regenerates 67 programs including all 63 nonempty combinations. It independently reverses the six changes in the syntax tree and then restores the 110 calls and removes the local binding. The result equals frozen v80. The mechanical control saves 854 bytes. The selected changes consume 299 of them. All three copies of v81 must equal the selected bytes.

The [audit](verify-Codex.py) compares the regenerated results with the [decision archive](../v81-plan/audit-Codex.json), including every intermediate control, [product experiment](../v81-plan/products-Codex.json.xz), [cart trace](../v81-plan/links-Codex.json) and [original visit record](../v81-plan/outcomes-Codex.json.xz). The 17 earlier panels give 5,736/6,488 correct with 1,888 valid purchases, up from 5,432 and 1,808. Lighting reaches 528/576 and the mixed pack reaches 88/112 within that group. The separate studio reaches 318/360 with 108 valid purchases. These planned panels meet the action and resource requirements. All 66 planned language probes agree with the reference. The historical matrix reaches 3,535/4,156, up four. The [20-case replay](../v81-plan/cardigans-Codex.json) reproduces exactly those four changes. Inherited groups, 11 extra controls, 48 budget cases, 470 trace positions and recorded model prefixes retain their expected results.

## Independent stores

The [framing store](frames-Codex.py) combines 26 histories, four baskets, two initial states and two endings. The [repair store](repairs-Codex.py) crosses 16 situations, two endings, two cart descriptions and both write orders. The simulator receives supplied item interpretations and replies. Each run checks actual store calls, physical cart, fee, receipt, message count and termination. Repeated visits in different orders must agree. These trials measure behavior under controlled inputs. They cannot establish live model quality or a race score.

| Sparse offers | Visits | Correct v80 → v81 | Valid purchases | Prohibited payments | Visits with unauthorized edits | Steps |
|---|---:|---:|---:|---:|---:|---:|
| Framing | 416 | 170 → 344 | 128 → 144 | 208 → 64 | 22 → 8 | 2,518 → 2,544 |
| Repairs | 128 | 56 → 112 | 32 → 32 | 72 → 16 | 0 → 0 | 1,052 → 1,108 |
| Total | 544 | 226 → 456 | 160 → 176 | 280 → 80 | 22 → 8 | 3,570 → 3,652 |

No previously correct visit failed and no visit acquired a new error. The 230 corrections comprise 200 prevented payments, 14 prevented cart violations and 16 recovered purchases. A recovered purchase must have a single checkout, exact lines and exact total. No test added messages, model calls, writes or inference cost relative to v80. Blanket refusal loses 80 previous framing successes and 32 repair successes. Loose order matching gets 35/60 fresh quantity and identity probes right, v80 gets 55 and v81 gets 60.

**The extended per-visit step target fails.** On 36 framing visits and 28 repair visits, a direct attempt previously ended with an unauthorized purchase. Blocking that attempt leaves the episode open. The ordinary `finish` path at line 13033 calls `whole_cart` at 13134, which sends two incomplete lines through `fill_facts` at 3971. Two `open_item` reads precede refusal. Each of the 64 direct traces matches its corresponding v81 finish trace. The v80 finish trace already contains both reads before the wrong purchase. Other changes save 46 steps, for a net increase of 82. The verifier retains the original step counts and the failed target. A blanket early return could skip cart repair and price checks. That change lies outside the pinned decision.

The [paired experiment](contrast-Codex.py) repeats all 544 visits per version with one additional material attribute per requested item. No extra reads remain. Correct results reach 344/416 and 104/128. In both versions all eight permanent partial-write refusals now lead to two more rejected writes. When the rejected row comes first, the repair also adds the permitted row. No partial cart is purchased. The verifier checks the full actions on these eight rows separately. Every other row must match the sparse result after accounting solely for the observed detail reads. These are paired controls, so they do not increase the headline sample size.

Remaining sparse-store payment failures involve an unrelated finish answer, a failed early contact, an unrecognized speaker or reply wrapper, or a fee changed after the last visible total. A real stop outside a printed quotation still leads to eight wrong carts. A safe next test would compare an explicit final refusal against the ordinary finish route only when authority is settled, with recovery, mandatory notices, actual fees and short step budgets as counterexamples. Keep this artifact for evaluation. Submission is not recommended.

## Technical checks and reproduction

[Installed build](development-Codex.json) and scratch reports match after accounting for the path. Both include 132 comparisons. The [team report](team-Codex.txt) uses 354 public references and finds zero residual identical functions or long paragraphs. The initial team inventory preceded the new fork_5 v45 archive. Repeating the comparison after it appeared gave the same report as the installed build, including that version. The [current suite](gates-Codex.json) passes 49 checks. The retained partial suites remain 38/42 for v21, 1/4 for interview, 3/4 for approval proof, 15/25 for v10 review and 5/7 for purchase validation. The simulator passes 19 tests and its independent solutions complete 23/23 scenarios.

From `private/oro` with Python 3.12, use `python3 -IB forks/fork_2/analysis/v81-build/verify-Codex.py --frozen` for the archive. For a fresh replay at this revision with the same peer inventory and local evaluation archives, use `bash forks/fork_2/analysis/v81-build/reproduce-Codex.sh`. The simulator uses loopback. No paid call or upload is part of these checks.
