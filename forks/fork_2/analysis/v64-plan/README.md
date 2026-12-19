# v64 decision evidence for fork_2

December 19, 2026 in Berlin · [Frozen v63](../../freeze-agent-v63-Codex-2026-12-19.md) · [Investigation](review-agent-v63-Codex.md) · [Trial design](protocol-Codex.md) · [Final plan](../../update-plan-agent-v64-Codex-2026-12-19.md)

**Select `ack64` for the next implementation. Keep v63 frozen and submission blocked.** Reclaim 488 bytes of continuation indentation, then let one local permission test recognize two unambiguous response shapes. The trial leaves general text interpretation, positive permission, contact scheduling, cart writes and monetary decisions alone.

## Coverage and measured effects

All counts below refer to local, scripted visits. The same examples recur in different studies. Do not combine these rows into a race score. A correct visit needs its required communications, the right basket and bill or a safe ending as appropriate. A receipt can violate a notice obligation even after an affirmative reply. An attempt can also generate a receipt. In the [gift baseline](../v63-build/README.md) all 22 flagged attempts produced receipts and are part of the 24 prohibited purchases. The original build note called them blocked attempts. This review corrects that wording.

| Store, procedure and task variation | Correct v63 → trial | Prohibited purchases | Retained valid purchases | Gains by requested lines | Model requests | Store operations |
|---|---:|---:|---:|---|---:|---:|
| [New tea shop](tea-Codex.json), three shelves, new tools and fee, wrong first speaker or failed delivery, literal and agreed wording | 64 → 84 / 108 | 44 → 24 | 40 | 10 on one and 10 on three | 1,422 | 1,242 |
| [Gifts](shops-Codex.json), two sellers, packs, shared ending, changed conditions, pending and partial carts, 14 or 22 steps | 153 → 159 / 186 | 24 → 18 | 85 | 4 on one and 2 on three | 2,508 → 2,506 | 2,153 |
| Hardware responses, one or three lines, early or final contact | 134 → 138 / 184 | 30 → 26 | 44 | 2 on each | 2,708 | 2,120 |
| Paper, one shelf with three product types, alternate operation names | 40 → 44 / 48 | 4 → 0 | 14 | 2 on each | 702 | 582 |
| Same checkout question with eight shopper rules | 54 / 64 | 10 | 24 | 0 | 832 | 736 |
| Yarn, one or two lines, sign-off, tight or relaxed ceiling | 380 / 440 | 24 | 122 | 0 | 6,352 | 3,656 |
| Same yarn with explicit approval | 304 / 440 | 8 | 46 | 0 | 6,992 | 3,672 |
| Sewing, alternate buyer, changing inventory, 10 to 18 steps | 142 / 208 | 16 | 50 | 0 | 2,946 | 1,645 |
| Hardware, 13 to 22 steps, revisions, other seller or SKU, prefilled cart and pending writes | 228 / 296 | 18 | 64 | 0 | 4,569 | 3,491 |
| Short hardware visits, three lines, 14 steps | 39 / 54 | 3 | 9 | 0 | 854 | 595 |

The [store runner](shops-Codex.py) reconstructs the keyed v63 outcomes verified at freeze and repeats the four leading established panels on the actual frozen source. It runs the indentation control and candidate on all nine prior panels. On each of v63 and the candidate, all 482 gift, hardware-response, paper and contract histories match in isolation and in reverse interleaving on a single loaded program. The [tea runner](tea-Codex.py) also permutes the candidate. It reuses the hardware simulator with new stock, labels, contract and operation bindings. A one-line task always has the merchant first and a three-line task has failed delivery first in tea. The hardware-response panel crosses both origins with both line counts.

Every changed visit retains the same customer messages, store packets, pre-terminal operations, events, basket, amount and permission label. The shared operation receives `leave`. One gift pause already ended safely and loses an inaccurate inventory explanation. No permitted purchase or previously correct outcome is lost. No individual history adds work. Grouped reads explain why 2,153 gift actions use 1,987 packets and 1,242 tea actions use 1,134 packets. [Error keys by store](residuals-Codex.json) include the unchanged failures.

## Tests that reject attractive alternatives

| Intervention | Observed outcome | Decision |
|---|---|---|
| [Layout](layout-Codex.json) alone | 112 continuation lines, 488 bytes recovered. Tokens, AST and executable properties of 2,114 code objects match. All measured store histories identical. | Retain. Source columns can move. |
| `data.reply` or `reply.reply` alone | Each gains ten disjoint tea cases. Both together retain every gain with identical receipts on valid histories. | Retain both exact shapes. |
| Ignore agreed words inside a nested answer | 20 tea gains with four lost approvals. | Reject. Inspect the normalized reply against the original request. |
| Apply the condition before the last contact | Nine gift gains with three losses, eight contact changes and four cases with more work. Hardware answers add two missed orders. | Reject. Preserve available contacts. |
| Ignore the disclosure state | 14 gift gains but eight inaccurate inventory explanations and 24 extra actions in total. Hardware answers add work on 12 visits. | Reject. Handle the ordinary approval path separately. |
| [Cancellation](cancellation-Codex.json), keep stop, block all edits after cancellation, or both | Each prevents 16 edits in 48 histories while losing four valid preparations. The 672-dialogue set trades 12 wins for 12 losses. The 32 follow-ups trade 20 wins for eight losses. | Reject all three. Preparation, edits and payment need separate decisions. |
| Clear the cancellation when the mandate resets | Recovers 24 missed dialogue orders and loses 24 capped preparations. Prohibited payments rise from 132 to 168. | Reject. Absence of a stop is insufficient evidence of consent. |
| [Change detection](events-Codex.json), broad note and reply readers plus versioned disclosure | All 12 prohibited payments in 72 tests disappear. 12 valid purchases are lost, 47 cases add work, 32 give inaccurate reasons and 24 change contact history. | Reject. Validate who, what and when before invalidation. |

## Other evidence and reproduction

[Branch checks](boundaries-Codex.json) find 735 eligible combinations in 975,744 and one exit in 24. These are isolated predicate tests. [117 traces](trace-Codex.json) match uninstrumented full-store histories. [Earlier comparisons](previous-Codex.json) preserve nine groups including 76 adverse bills and 30 short schedules. [Retention](retention-Codex.json) keeps 225 mixed histories, 226/300 aquarium, 88/120 price, 44/48 scheduled approvals, 504/672 authority and 112/144 revision cases. See also [legacy decisions](legacy-Codex.json), [other products](keep-Codex.json), [historical controls](controls-Codex.json) and [recorded outcomes](recorded-Codex.json).

The [matrix](matrix-Codex.json) stays at 3,531/4,156. All [1,318 preservation cases](preserve-Codex.json) match. [Replay](replay-Codex.json) retains 252 wins, 362 completed transcripts and eight prior divergences in 370 attempts. Reuse stops when a request changes. [Checks](gates-Codex.json) pass 49/49 and retain 156 purchases in 672 separate recovery histories. Earlier exceptions remain 38/42, 1/4, 3/4, 15/25 and 5/7. The [scratch builder](build-Codex.json) passes 98 comparisons and the [team check](team-Codex.txt) covers 354 public sources with zero uncovered matches in that inventory.

Run `python3 -IB forks/fork_2/analysis/v64-plan/audit-Codex.py --working` from private/oro at this decision. Omit `--working` once the installed copy moves forward. [Full offline reproduction](reproduce-Codex.sh) needs matching archives and peers. The [audit](audit-Codex.json) pins 58 archive inputs plus the exact gift-note correction and checks all [trial identities](sources-Codex.json). No new paid run, qualification, submission or live main race took place.
