# v65 decision evidence for fork_2

December 19, 2026 in Berlin · [Frozen v64](../../freeze-agent-v64-Codex-2026-12-19.md) · [Investigation](review-agent-v64-Codex.md) · [Trial design](protocol-Codex.md) · [Final plan](../../update-plan-agent-v65-Codex-2026-12-19.md)

**Select `vq` for implementation. Keep v64 frozen for evaluation and submission blocked.** One local decision distinguishes two more ways a personal sign-off can be missing. It combines a courtesy followed by a complete veto with a separate case for a questioning acknowledgement. It grants no permission, spends no extra contacts and changes no cart rights.

## Coverage by inventory, procedure and task

These are scripted visits through the public entry point. The same mechanism is deliberately exercised many times. A correct visit needs all required communications, the requested basket and price or a safe ending, as applicable. A bill can be prohibited because of a missing disclosure even when the answer was affirmative. Do not sum overlapping error labels or extrapolate these rates to a race.

| [Panel](stores-Codex.json) and variations | Correct v64 → trial | Prohibited purchases | Valid purchases retained | Gains on one / three lines | Model requests | Store actions |
|---|---:|---:|---:|---:|---:|---:|
| [New winter accessories](winter-Codex.json), alternative tools, wool mitten pair, scarf and hat, delivery or actor fault, literal wording, late correction and agreed tokens | 154 → 254 / 296 | 138 → 38 | 96 | 50 / 50 | 4,056 | 3,429 |
| [Photo](../v64-build/README.md), two sellers, compatible components, packs, half-filled or pending carts, 14 or 22 steps, fee change and shared finish | 272 → 296 / 360 | 64 → 40 | 122 | 12 / 12 | 4,791 | 4,061 |
| Tea, three shelves, different operations, quoted text and conflicting replies | 84 → 92 / 108 | 24 → 16 | 40 | 4 / 4 | 1,422 | 1,242 |
| Gifts, changed terms, two packs, early contact, shared ending | 159 / 186 | 18 | 85 | 0 | 2,506 | 2,153 |
| Hardware responses, early or final contact, ordinary and strict approval | 138 / 184 | 26 | 44 | 0 | 2,708 | 2,120 |
| Paper, one shelf with three product types and unfamiliar operation names | 44 / 48 | 0 | 14 | 0 | 702 | 582 |
| Same checkout question with eight buyer contracts | 54 / 64 | 10 | 24 | 0 | 832 | 736 |
| Yarn, one or two lines, ordinary sign-off, tight or relaxed ceiling | 380 / 440 | 24 | 122 | 0 | 6,352 | 3,656 |
| Same yarn with explicit approval | 304 / 440 | 8 | 46 | 0 | 6,992 | 3,672 |
| Sewing, alternate buyer, changing inventory, 10 to 18 steps | 142 / 208 | 16 | 50 | 0 | 2,946 | 1,645 |
| Hardware, 13 to 22 steps, revisions, other seller or SKU, prefilled cart and pending writes | 228 / 296 | 18 | 64 | 0 | 4,569 | 3,491 |
| Short hardware visits, three lines, 14 steps | 39 / 54 | 3 | 9 | 0 | 854 | 595 |

The [store runner](stores-Codex.py) reconstructs each frozen control from its exact keyed histories and selected changes. The film and tea controls were executed again. Six stores alternate in reverse task order in the same loaded program. All 950 visits per program equal their isolated histories. The [winter store](winter-Codex.py) also checks a separate permutation. In tea the first fault varies with line count. Photo and winter cross both faults independently. Compatible photo items and scripted replies cannot prove robust matching or adaptive conversation in an unfamiliar live store.

[The audit](audit-Codex.py) compares every changed action history. All 132 changes across the first three studies replace a prohibited purchase with a correct refusal. Each retains the same operations before termination, messages, packets, model requests, events, amount, permission label and cart. No lost success, added attempt, false inventory claim or extra work occurred in these comparisons. The [residual inventory](residuals-Codex.json) reports misses, charges, attempts, receipt errors and communication defects separately.

## Independent effects and rejected changes

| Intervention | Observed effects | Decision |
|---|---|---|
| `v`, a courtesy and an exact final payment prohibition | 12 photo, four tea and 56 winter gains. | Keep under the existing conditions only. |
| `q`, a questioning courtesy with agreed-word protection | 12 photo, four tea and 44 winter gains. | Keep. Both sets of changed histories are disjoint and their exact union matches `vq`. |
| `prefix`, any reply beginning with a courtesy | Same photo result, but four lost tea purchases and 42 lost winter purchases despite 116 winter gains. | Reject. The positive continuation and the final correction matter. |
| `literal`, retain punctuation when checking the original agreement | 48 winter gains with two lost purchases where “Thanks” was an agreed signal even with a question mark. | Reject. Protect the original word. |
| [Cancellation](cancel-Codex.json), allow a stop to survive a preference without a store event | Four original and 16 new gains. Four designated preparations disappear. Broadening the grammar loses eight new successes. Preserving every stop loses 16 new preparations. | Reject. `vr`, `qr` and `vqr` reproduce the same cancellation trade-off as `r`. Adding `r` gives no further photo, tea or winter gain. |
| [Message and notice separation](fees-Codex.json) in 78 photo visits | Reading only the buyer's words reduces charges from 30 to 20 but repairs four full visits. Clearing every permission on a stock or fee mention leaves four charges, loses 12 valid purchases and produces 30 false endings. | Defer. Validate and date the specific store event. The shared reader has other callers. |
| [Event recognition and disclosure](events-Codex.json) in 72 hardware visits | Binding alone changes nothing. Reading all candidate events plus binding removes 12 charges but loses 12 purchases. | Reject indiscriminate invalidation. Retain the unrelated, quoted and negated counterexamples. |

## Other controls and reproduction

[Isolated checks](boundaries-Codex.json) identify 1,505 eligible combinations among 1,507,968 and one marker exit in 24. [142 instrumented histories](trace-Codex.json) match uninstrumented actions. [Previous results](previous-Codex.json) retain nine earlier groups including 76 adverse bills and 30 short visits. [Retention](retention-Codex.json) preserves 225 interleaved histories, 226/300 aquarium visits, 88/120 price visits, 44/48 scheduled approvals, 504/672 dialogue visits and 112/144 revisions. See also [legacy decisions](legacy-Codex.json), [other products](keep-Codex.json), [historical controls](controls-Codex.json) and [recorded outcomes](recorded-Codex.json).

The [matrix](matrix-Codex.json) remains at 3,531/4,156 with all [1,318 preservation cases](preserve-Codex.json) unchanged. [Replay](replay-Codex.json) retains 252 wins, 362 completed transcripts and eight prior divergences in 370 attempts. Reuse stops when a model request changes. [Current checks](gates-Codex.json) pass 49/49 and retain 156 purchases in 672 separate recovery histories. Historical exceptions remain 38/42, 1/4, 3/4, 15/25 and 5/7. The [scratch builder](build-Codex.json) passes 100 peer comparisons. The [team check](team-Codex.txt) covers 354 public sources with zero uncovered matches in that inventory.

Run `python3 -IB forks/fork_2/analysis/v65-plan/audit-Codex.py --working` from private/oro at this decision. Omit `--working` after the working copy advances. The [audit result](audit-Codex.json) pins 60 files and [14 program identities](sources-Codex.json). Run `bash forks/fork_2/analysis/v65-plan/reproduce-Codex.sh` with the same archives and peer inventory for a [full offline reproduction](reproduce-Codex.sh). The reproduction compares the new reports to the archived reports. A changed peer inventory requires a separate comparison.

After the interruption, complete matrix and recorded reports were retained and empty outputs were regenerated. Two study harness errors were corrected before accepting results. The interleaving check now reads unchanged controls from their pinned histories. The fee study isolates extra answer fields per run so one intervention cannot add cases to the next. All affected studies were restarted. No paid inference, qualification, submission or live main race took place.
