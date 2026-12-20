# fork_2 v81 experiments against frozen v80

20 December 2026 in Berlin · [Protocol](protocol-Codex.md) · [Failure analysis](review-agent-v80-Codex.md) · [Decision](../../update-plan-agent-v81-Codex-2026-12-20.md) · [Audit](audit-Codex.json)

## Scope and controls

The [v80 freeze](../../freeze-agent-v80-Codex-2026-12-20.md) pins 899,871 bytes. The [generator](trials-Codex.py) binds the existing regular expression function locally in `note_reply`. Reversing the binding and 110 calls reproduces the original AST. The mechanical control saves 854 bytes and reproduces every studio state. The study generates 63 nonempty combinations of six choices, the frozen source, the mechanical control and two adverse policies. Each of the 67 programs fits the exclusive 900,000-byte limit. The historical control named `c` is separate from the singleton `quoted_cancel`. All trial sources are regenerated and checked against the exact bytes executed.

**The selected combination is a disposable experiment.** Its 899,316 bytes have SHA-256 `638a5d367ebd9fde9faaea157508779150d3daa8a462087429cb7fc3777cbd94`. The current source, distribution and versioned artifact remain v80. No live or paid evaluation was used.

## Results by store and capability

The [records](outcomes-Codex.json.xz) store the complete frozen observations and every changed row, including intermediate states. Each cell below compares frozen v80 with the selected combination. The 17 earlier panels do not include the new studio. Some wrong-cart and wrong-receipt flags overlap other errors. Physical effects, including prohibited edits followed by refusal, determine the outcome.

| Panel | Visits | Correct | Prohibited payment | Prohibited edit | Valid paid |
|---|---:|---:|---:|---:|---:|
| [Portable lighting](../v80-build/lighting-Codex.py) | 576 | 432 → 528 | 112 → 48 | 16 → 0 | 160 → 176 |
| [Pack and two clips](../v80-build/packs-Codex.py) | 112 | 48 → 88 | 56 → 16 | 0 | 32 |
| Café | 512 | 424 → 496 | 80 → 16 | 8 → 0 | 144 |
| Music shop | 512 | 416 → 448 | 80 → 64 | 0 | 112 → 128 |
| Camping | 464 | 368 → 400 | 48 → 32 | 0 | 64 → 80 |
| Awards | 448 | 384 → 400 | 48 | 0 | 176 → 192 |
| Pottery | 448 | 368 → 384 | 64 | 0 | 144 → 160 |
| Price comparisons | 432 | 432 | 0 | 0 | 176 |
| Receipt formats | 96 | 88 | 8 | 0 | 40 |
| Physical cart | 40 | 36 | 4 | 0 | 4 |
| Stationery | 336 | 288 | 48 | 0 | 108 |
| Gardening | 240 | 228 | 12 | 0 | 104 |
| Cancellation and custom instructions | 176 | 176 | 0 | 0 | 0 |
| Gifts | 656 | 528 | 64 | 0 | 144 |
| Spare contacts | 192 | 176 | 16 | 0 | 64 |
| Woodworking | 688 | 600 | 56 | 0 | 200 |
| Bookbinding | 560 | 440 | 72 | 0 | 136 |
| **Earlier panels** | **6,488** | **5,432 → 5,736** | **768 → 568** | **24 → 0** | **1,808 → 1,888** |
| [New studio](studio-Codex.py) | **360** | **160 → 318** | **160 → 36** | **28 → 6** | **96 → 108** |

On the earlier panels missed orders fall from 256 to 176. Eight repeated rejected writes and 16 wrong-receipt flags persist. Of the 304 changed action sequences, 200 block a charge, 24 suppress unauthorized edits and 80 complete a previously missed purchase. Across the new studio there are 124 prevented charges, 22 prevented edits and 12 recovered purchases. The 42 remaining errors cover a failed earlier contact, an unrelated product answer, a report by an unrecognized speaker and an inscription with a second instruction. The results describe designed scenarios. They do not predict the distribution of competition tasks.

The [effect checks](pairs-Codex.py) reject any lost success, added error, extra step, model use, expense or contact in an individual visit. A recovered purchase must replace exactly the final refusal with one allowed checkout, with a matching cart and receipt. Suppressed charges must preserve the prior action sequence up to checkout. Suppressed edits must remove just the forbidden writes. All other public actions must match. These panels exercise the real agent after supplying the interpretation and replies. They use zero model calls. Earlier panels retain 18,690 messages, reduce steps from 38,370 to 38,322 and writes from 4,540 to 4,492. Checkout attempts move from 2,576 to 2,456. Studio messages stay at 1,020, steps fall from 2,084 to 2,040, writes from 344 to 300 and attempts from 256 to 144.

## Interaction tests

The 90 studio visits are a subset of the 360, counted once. Thirty histories cross one, two or three rollers plus one canvas. The larger run crosses prefilled and empty carts with direct and recovery endings. It repeats 60 visits in opposite orders per program. All 63 combinations preserve prior successes on the 90 visits. The two comparison columns use 33 correct visits for the frozen reference and 78 for the full selection.

| Change | Correct alone | Correct when omitted | Contribution at full selection |
|---|---:|---:|---:|
| b, initial money condition | 33 | 74 | 4 |
| s, request scope | 37 | 48 | 30 |
| q, quotation and prior scope | 36 | 57 | 21 |
| w, shipping cost question | 35 | 57 | 21 |
| c, cancellation inside quoted text | 36 | 75 | 3 |
| h, later wait or reported approval | 35 | 63 | 15 |

The individual gains sum to 14. Together the changes correct 45 visits. On the 112 pack visits the money reader alone stays at 48, the scope reader reaches 80 and both reach 88. Both readers together reach 180/360 in the studio. On 66 quantity and product comparisons the original readers each miss five valid forms. The joint readers miss zero and accept zero mismatches. Allowing any quantity also scores 318/360 but accepts 30 wrong quantities in each reader. Keeping the payment hold unconditionally corrects 170 cases and loses 60 prior successes, reaching only 270/360. Both alternatives are excluded.

The [additional controls](links-Codex.json) include the 12 interpreted revisions and eight traced cart recoveries. A broad quotation test changed temporary cancellation state on 32 of 176 buyer-defined instruction controls even though the final actions agreed. Requiring recognized opening scope restores every intermediate state. The shared order expression is called through its defining class so the isolated reader also works on the original minimal request objects. The historical tests keep their original expectations. The gate runner now waits for the reference comparison it reads.

## Historical cases with new outcomes

In the 4,156-case historical matrix the selected trial moves from 3,531 to 3,535 correct. The additional four successes are outside the 17 dispatch panels. The [independent repeat](cardigans-Codex.py) replays the original 20 decisions with frozen v80, the amount reader, the scope reader and the combination. Only the scope reader is necessary for the four changes. The [stored actions](cardigans-Codex.json) show four 2,200-cent checkouts prevented. Both browse-only routes also avoid the edit. Both personal-payment routes preserve the two authorized units. The other 16 observations match, including two outstanding errors where the interpretation says two and the request says one. The verifier checks the original signature for every other group and the rescored signature for these 20 visits.

The 470 historical trace entries include 96 function entries now located at the added local binding. The assertion checks both this binding and the unchanged original counter update immediately following it. The other 374 entries retain their source correspondence, including the guarded cancellation test. After coordinate mapping the original traces and recorded responses must match.

## End-to-end mixed alternatives

The unchanged mixed panel has 23 tasks and six simulated model behaviors per task. The [six reader experiments](products-Codex.py) change only disposable sources. The [archive](products-Codex.json.xz) includes each changed decision and the [independent evidence probes](evidence-Codex.py). Extra cost counts visits whose simulated spend rises. No existing win was lost in this panel. New wrong orders replace failures that were previously declines.

| Evidence required before treating amount as a price | Correct / 138 | Wrong orders | Visits with higher cost | Accepted reads / 24 |
|---|---:|---:|---:|---:|
| Frozen or selected dialogue changes | 20 | 5 | 0 | 0 for frozen |
| Reconcile explicit quantities | 42 | 11 | 2 | 12 |
| Also require an answer on every item | 39 | 5 | 2 | 10 |
| Verify active conditions for the assigned item | 40 | 10 | 1 | 6 |
| Verify active conditions on a single item | 39 | 10 | 1 | 6 |
| Verify active conditions and require answers | 39 | 5 | 1 | 6 |
| Single item plus selected dialogue changes | 39 | 10 | 1 | 6 |

The 24 probes cross six sets of product facts with unchanged or changed price and consistent or conflicting quantities. None of the alternatives accepts a conflicting count. All six can validate a count with only a finish preference when color remains unresolved. A successful read does not prove a correct order. No reader change is selected.

## Independent checks and reproduction

The selected source retains all 19 inherited groups, 11 additional controls, 48 budget cases, 26 store families, 739 alternating cases and 470 traced transitions. The mixed and stressed decisions remain 20/138 and 16/74. The [technical gates](gates-Codex.json) retain 49 current passes and partial historical results of 38/42, 1/4, 3/4, 15/25 and 5/7. The [peer comparison](comparison-Codex.json) covers 130 programs. The highest unpublished structural and prompt Jaccard similarities are 0.313374 and 0.741401. The [public comparison](team-Codex.txt) covers 354 references and finds no shared nonpublic function or long paragraph in the comparison set. The 67 duty and 56 hold checks pass. These technical results are separate from functional acceptance.

From `private/oro` with Python 3.12, run `python3 -IB forks/fork_2/analysis/v81-plan/verify-Codex.py --archive`. This reconstructs the source identities and rescores the stored rows. Use `bash forks/fork_2/analysis/v81-plan/reproduce-Codex.sh panels` to rebuild the paired tests in a fresh directory. Omit `panels` to include the technical checks, peers and original local archives. Historical response reuse stops at the first changed model request.
