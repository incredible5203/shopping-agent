# fork_4 v37 · implementation and freeze evidence

December 19, 2026 · [decision](../../update-plan-agent-v37-2026-12-19.md) · [planned edits](../v37-plan/trials.json) · [corrections](trials.json) · [replay and verification](replay.md) · [manifest](out/verified.json)

The frozen v36 reference is `e1dd4c6a3353d4b429d4db3a95f596b2353f7601`. Plan `ffefa2b31c9c3de70f5e54eac21a0551a96478fc` selected CVLGEJRTH. Source `894ef4c8f528f443e8da4538942b9343635e2d03` reproduced the original 899,269-byte trial. An independent correction probe stopped that build. Source `7f92fe38efc30ae282f3ac96b166f88356f3ff72` adds A, B and U. It contains 899,616 bytes, leaves 383 usable bytes and hashes to `4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46`. The capacity pass changes only spaces around comparison operators. The installer checks the compressed and uncompressed variants for syntax and compiled equivalence.

## Why the first implementation was held

A verified switch can leave a line-specific rejection even when the shopper later returns to the original specification. The first implementation used the more restrictive supply receipt check in the edit path. After a grouped detail read, `read_extra` could explain the step difference even when `supply_extra` could not. The end path already understood this case. A separate envelope mismatch affected corrections under `answer` or `response`. Repeating the new target with a period could also clear the old rejection.

The [162-case comparison](out/repair.json) crosses edits before and after a cart move, one to three lines, no read, separate reads and grouped reads. Each column includes six cases for each reply and read combination.

| Trial | Valid returns retained / 72 | Reorders after a repeated target with a period / 18 |
| --- | ---: | ---: |
| Frozen v36 | 72 | 18 |
| Intermediate v37 | 24 | 12 |
| A alone | 36 | 18 |
| B alone | 48 | 12 |
| U alone | 24 | 0 |
| A, B and U | 72 | 0 |

* A shares the grouped progress check with the end path. The correction also needs one new action, the preceding step, no pending replies, an exact current envelope and explicit non-replay. It leaves general supply proof unchanged.
* B accepts a single alternate answer key for a correction while there is a pending rejection. Conflicting secondary text, missing proof and replayed envelopes cannot clear it. It adds no purchase authority.
* U strips one final period from the switch before checking repetition. A alone exposed six more incorrect reorders. Include U with A. Roll back the veto and its dependent end handling together on a corrected purchase regression.
* All 90 adverse cases stay unordered in the corrected trial. The controls include ordinary repetitions, replay, contradictory replies and extra envelope fields. A blocked order does not itself prove a justified refusal.

## Physical verification

Each run opens either [source](../../agent.py) or [distribution](../../dist/agent.py) and checks the actual bytes. The [source jobs](out/jobs-source.json), [distribution jobs](out/jobs-distribution.json) and matching [source](out/controls-source.json) and [distribution](out/controls-distribution.json) records cover 146 retained families with 18,328 overlapping observations, all 34 original inherited checks and 11 controls per path. The 14 additional panels per path use the historical slot name CVLGEJRTH for comparing saved outputs. The physical pin and load counts are recorded separately. Results from the interrupted initial build do not count.

| Check | Result per file |
| --- | --- |
| [Three schedules](out/extras-source-ORDER_T.json) over the [342-case grid](../v37-plan/out/strata-final.json) | 58 correct purchases retained. Wrong purchases fall from 42 to 12 with 30 fewer contacts and 30 additional aggregate steps. There is no recovered purchase here. |
| [Correction messages](out/extras-source-LIVE.json), [cart boundaries](out/extras-source-BOUNDARIES.json), [grouped responses](out/extras-source-GROUPS.json) and [interference](out/extras-source-JOINTT.json) | 132 live fixture corrections, 232 boundaries, 192 grouped cases and 144 combined cases match the planned outcomes. |
| [Tail lengths](out/extras-source-TAILS.json) and [message lengths](out/extras-source-LENGTHS_T.json) | 63 valid buys retained. Of 63 prevented bad buys, 42 become finished declines and 21 remain open when the shopper gives only a delivery status for a required reply. The 936 message cases retain 144 additional complete sends and 36 more completions. |
| [Allocation and catalogue](out/extras-source-SPECIFICT.json), [race fixtures](out/extras-source-RACE.json), [finish](out/extras-source-FINISH.json), [notices](out/extras-source-NOTICES.json), [shapes](out/extras-source-SHAPES.json), [direct edits](out/extras-source-DIRECT.json) and [intervals](out/extras-source-INTERVAL.json) | 10,016 allocation masks, 210 product cases, 84 search cases, 108 page checks and the separate duties, interaction and receipt digests match. |
| Fresh [source](out/independent-source.json) and [distribution](out/independent-distribution.json) | 288 cases each. All 96 legitimate restorations retain the full action trace and total. No orders follow 120 repeated, replayed, unmarked or conflicting replies, 24 excessive fees or 24 exhausted message budgets. |
| Fresh [persistent stock](out/persistent-source.json) and [second path](out/persistent-distribution.json) | The initial 24 cache-only stock perturbations allow 16 multi-line orders in both versions. `whole_cart` rereads the stocked listings, asks and receives a new yes. With both the cache and the store reporting unavailable, 0/24 orders on each path. |
| [Grouped edit faults](out/faults-source.json) and [second path](out/faults-distribution.json) | 18 valid returns complete. All 180 malformed cases retain the rejection. These include incomplete groups, mismatched IDs, old or extended deliveries, fractional steps, inconsistent progress, unused records, conflicting text and absent replay flags. |
| Fresh [660-case cross](out/cross-source.json) and [second path](out/cross-distribution.json) | Of 324 basic cases, 126 valid buys remain. Incorrect copies fall from 126 to 120. The 192 wording cases prevent six additional copies. The 144 boundary cases keep the same final actions. A different price, a field outside `facts` and an alternate key on the initial reply remain important gaps. |

The purchase-approval flag in these fixtures is sampled before fallback, so a later valid order also requires inspecting the transmitted question, last answer and final call. The persistent stock control distinguishes this path from an order with unresolved stock. All rows here are scripted, potentially overlapping cases. They cannot establish a live score.

## Build boundary

The [shared build check](out/gate.json) passed against 452 peers. The highest unpublished structural and prompt similarities were 0.406369 and 0.756477. Both independent static reports show zero unexplained matches. The 36-case cost control holds at 294 requests and simulated USD 0.0441. Interleaved median CPU and elapsed deltas were +0.0735 and +2.943 ms on source, +0.091 and +0.7784 ms on distribution. Separate limit medians were +3.8972 and −0.2641 ms. Neither path raised a review flag. These timings under concurrent load cannot demonstrate a speedup.

The inherited limit and trace readers use an internal directory named `source` on both runs. The outer path and loader counts identify the actual file. A separate second build check and a committed manifest are required to create the version. No paid evaluation, practice run, registration or submission. Keep release on hold.
