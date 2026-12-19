# fork_2 v63 trial results

December 19, 2026 in Berlin · [Frozen v62](../../freeze-agent-v62-Codex-2026-12-19.md) · [Investigation](review-agent-v62-Codex.md) · [Trial design](protocol-Codex.md) · [Decision](../../update-plan-agent-v63-Codex-2026-12-19.md)

**Select `scope` for development. Keep v62 installed.** The selected trial treats a limited set of acknowledgements as insufficient for required personal sign-off. It also stops the fallback order gate from proceeding after the permission check withheld authorization. The broader alternatives either lose permitted purchases or require extra work. Unsafe payments and edits remain reproducible.

## 1. Inventory, request and procedure coverage

The comparisons use identical histories within each row. A correct result requires the required communications and a correct purchase or safe ending. An attempted charge, an actual charge, a missing explanation and a missed order are distinct. Rows overlap. The new answer, contract and paper panels use an independently labelled shopper and the packet-aware hardware fixture. The store fixtures share code.

| Panel and variation | Correct v62 → trial | Prohibited charges | Valid purchases retained | Gains by requested lines | Model requests | Store operations |
|---|---:|---:|---:|---|---:|---:|
| [Hardware replies](answers-Codex.json), one or three lines, 14 or 22 steps, mixed inventory | 110 → 134 / 184 | 56 → 30 | 44 | 10 on one, 14 on three | 2,708 | 2,120 |
| [Same question, different customer rules](contracts-Codex.json), eight contracts | 40 → 54 / 64 | 24 → 10 | 24 | 7 on each size | 832 | 736 |
| [Paper goods](mixed-Codex.json), one shelf, three products, different operations and fee | 28 → 40 / 48 | 16 → 4 | 14 | 6 on each size | 702 | 582 |
| [Yarn with sign-off](panels-Codex.json), tight or relaxed ceiling, 12 or 19 steps | 346 → 380 / 440 | 66 → 24 | 122 | 18 on one, 16 on two | 6,352 | 3,656 |
| Same yarn, explicit approval procedure | 304 → 304 / 440 | 8 → 8 | 46 | 0 on each size | 6,992 | 3,672 |
| [Sewing](panels-Codex.json), different buyer, notes, 10 to 18 steps | 134 → 142 / 208 | 28 → 16 | 50 | 4 on each size | 2,946 | 1,645 |
| [Hardware](panels-Codex.json), sellers, two packs, same-price SKU, revisions, pending writes, 13 to 22 steps | 220 → 228 / 296 | 26 → 18 | 64 | 4 on one, 4 on three | 4,601 → 4,569 | 3,499 → 3,491 |
| Same shop, three lines with 14 steps | 39 → 39 / 54 | 3 → 3 | 9 | 0 | 854 | 595 |

Every previously valid purchase remains identical by key. No trial history in this table adds a work request, operation, customer contact or receipt error. The 184 visits include 86 with grouped reads. Both programs use 1,953 store requests there. The paper comparison repeats the 48 isolated visits interleaved with 48 matching hardware visits on each program. Results agree exactly. [Original retry controls](retry-Codex.json) improve sign-off wording from 28 to 32 correct out of 32. The 24 explicit successes and eight missed corrections or quotes stay unchanged.

* In the 184-visit test, 26 orders disappear and 24 tasks become correct. Two still lack the correct question. An incomplete procedure remains a failure after an unsafe action is prevented. [Residuals](residuals-Codex.json) separate cart size, answer and event for each panel.
* The 296-visit panel has 15 changed histories. Four late-event cases now end correctly, four unclassified-event cases avoid a charge but still lack a notice, and four orders are stopped before the store has to reject them. Only those last four lose a store-generated price event. Three paused cases change their ending without gaining a correct task. Eight fewer operations come from avoiding two three-operation and two one-operation continuations.
* The selected response forms help both sign-off retry sources. In 34 visits per origin, results improve from 20 to 32 correct. A nested acknowledgement remains unsafe twice per origin. An explicit grant after a thank-you, a quoted veto or a correction remains untouched even where the existing positive parser misses it.

## 2. Interventions and losses

The [source generator](trials-Codex.py) rebuilds 14 [programs](sources-Codex.json) including three controls. Each trial is disposable. [The 94 traces](trace-Codex.json) agree with their uninstrumented actions. [418,176 branch checks](boundaries-Codex.json) admit exactly 441 combinations. One of 24 exit combinations stops the fallback. These are predicate checks, not independent shopping episodes.

| Trial | Discriminating observation | Decision |
|---|---|---|
| `n` skips the permission, `nm` also sets an ending marker | Both have 17 extra-work cases and 17 inaccurate reasons on 184 visits. In sewing `nm` has twelve of each. | Both incomplete. The order gate must observe the stop before dispatch. |
| `dispatch` changes the order gate alone | No history changes on 184 visits. | A marker producer is needed. |
| `early` applies the marker with unused contacts and leaves the gate unchanged | Seven changed contacts and two new misses on spare-message controls. | Keep contact exhaustion. |
| `expanded` removes the inactive-disclosure condition with the gate change | Six extra-work cases and four newly inaccurate reasons. | The ordinary approval path needs separate work. |
| `strict` requires affirmative evidence for every approval | Prevents many bad orders but loses 26 previously valid orders on the 184 visits, 76 in sign-off yarn and 28 in sewing. | Reject this change to the shared approval reader. |
| `block` combines the neutral and exit changes without the request constraints | Looks safe on the five earlier panels. It loses eight permitted purchases on 64 contract controls. | Reject despite its aggregate gain. |
| `intent` requires a personal sign-off phrase. `literal` instead protects words already in the request. | Each loses four purchases, in disjoint groups. | Both restrictions are required together. |
| `short` uses both protections with two neutral expressions. `scope` also covers “Noted” and “Thank you very much”. | Gains rise from 16 to 24 on 184 visits. Both retain all 24 permitted contract orders. | Select `scope` only. |

## 3. Historical checks and reproducibility

[Earlier comparisons](previous-Codex.json) match nine groups by history including bills, short reserve, mixed inventory and recovery. [Retention](retention-Codex.json) includes 225 interleaved histories, 226/300 aquarium, 88/120 price, 44/48 scheduled approvals, 504/672 authority and 112/144 revision cases. See also [legacy decisions](legacy-Codex.json), [other products](keep-Codex.json), [historical controls](controls-Codex.json) and [earlier paired outcomes](recorded-Codex.json).

The [matrix](matrix-Codex.json) remains at 3,531/4,156. Its gains against the older control predate this trial. All [1,318 preservation cases](preserve-Codex.json) match. [Recorded replay](replay-Codex.json) preserves 252 wins, 362 completed transcripts and eight prior divergences in 370 attempts. The [checks](gates-Codex.json) pass all 49 current cases and retain 156 orders in the separate 672 recovery histories. Historical exceptions remain 38/42, 1/4, 3/4, 15/25 and 5/7. The [builder](build-Codex.json) passes 96 peer comparisons. [Team comparison](team-Codex.txt) covers 354 public sources with zero uncovered matches in that inventory.

Run `python3 -IB forks/fork_2/analysis/v63-plan/audit-Codex.py --working` from private/oro at this decision. Omit `--working` to check frozen v62 once the installed copy moves forward. [Full offline reproduction](reproduce-Codex.sh) needs matching peer files and historical archives. The [audit](audit-Codex.json) pins 53 frozen inputs, reconstructs the trial and checks that only two method bodies changed. No live model, qualification, paid evaluation, public submission or main-race score was produced.
