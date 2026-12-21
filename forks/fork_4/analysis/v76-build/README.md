# fork_4 v76 · Payment evidence after a standalone confirmation

December 21, 2026 · [Decision](../../update-plan-agent-v76-2026-12-21.md) · [Frozen control](../../agent_v75.json) · [Replay](replay.md) · [New merchant tests](challenge.md) · [Manifest](out/verified.json) · [Record](../../agent_v76.json)

**Local freeze only. Release remains on hold.** The new evidence prevents an immediate second order request in a narrow, verified payment sequence. It leaves the episode open when no safe next action is known. A rejected second request and an actual duplicate charge are separate outcomes. No live provider, paid evaluation or submission was used.

| Input | Commit or digest | Bytes |
| --- | --- | ---: |
| Frozen v75 | `5d93f852e9d85c157a883da0fcf3e5a49dc4dc1e` · `23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d` | 899,912 |
| [Decision and 23 trials](../v76-plan/out/verified.json) | `0d5d62a7881b5131f78d7709b9063fa5ec7fe036` · SIXY | 899,991 |
| Working source | `6d0c43519d196b457087db8c05cacd02b56d98f4` · `b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb` | 899,991 |

The first [shared build](out/gate.json) passed against 521 peers. The [archive check](../../dist/gate-v76.json) uses its own independently recomputed comparisons. The two physical files each passed 211 [inventory comparisons](out/origin-source.json), including 195 distinct hashes and zero unexplained matches. The [distribution inventory](out/origin-distribution.json) agrees. Eight bytes remain under the strict limit.

## Implementation and rollback

1. [HrCore.deferred_offer](../../agent_v76.py#L16433) shares the total condition across standalone, free and included delivery. Only free delivery sets the fee condition. Preserve the prior hold, withdrawal, equality, currency and public early-return behavior. The equivalence checks include 5,712 state comparisons, 300 sequences, 111 monetary conditions and 96 earlier shop episodes. This saves 351 bytes. Revert this separately only if room for the rest has been established.
2. [CartGate.message_evidence](../../agent_v76.py#L9878) runs the new branch after the existing approval and cancellation checks. At the second step, a standalone plain reply such as “I confirm this order!” can supply evidence through [simple_sale](../../agent_v76.py#L9472). No new consent is issued. Additional clauses, a one-use grant, missing delivery evidence or a different basket do not qualify for the added protection.
3. [Runtime.act](../../agent_v76.py#L2026) checks the fresh add, ask and buy sequence, the current consent key, the merchant response and its order identifier. The established path retains paid_at and paid_echo. In the new path paid_now suppresses a repeated debit at the same step. It cannot authorize a refund, a new attempt or a fabricated refusal. Roll the writer and [reader](../../agent_v76.py#L2011) back together. The writer and reader together consume 430 bytes. Three of the 1,242 class methods changed. The top-level functions are unchanged.

## Measurements on the working and distribution paths

The [physical comparison](out/paired.json) exercises 17 suites on each actual file, with nested public, wording, receipt, product and history tests. Each deterministic result matches its pinned planning measurement. The panels overlap. Counts are separate.

| Panel | v75 → v76 | Interpretation |
| --- | --- | --- |
| [390 new shop episodes](out/challenge.json) | Unsupported second calls 180 → 153. All second calls 300 → 273. Closed 345 → 318. | Kitchen timer in HKD, garden hose in NZD and wool blanket in CAD. Three standalone replies × three new receipt and budget settings × three stores explain all 27 changes. All 90 free acknowledgments, 30 warranted retries, 30 exits, 375 first orders and 390 contacts survive. Both paths use 2,805 model calls. Fifteen stale step attempts remain. |
| [63 continuations and 219 visits](../v76-plan/out/visitsY.json) | Second orders 39 → 36, open 18 → 21. Pre-purchase correctness 132 → 132. | The control merchant refused all 39. The three changed episodes each stop after a recorded payment. All 69 supported pre-purchase orders remain. |
| [Financial scenarios](../v76-plan/out/proofY.json) and [contract variants](../v76-plan/out/narrowY.json) | Unsupported actions 78 → 72 of 180 and 306 → 291 of 432. | Preserve 84 and 117 credited fulfillments respectively. Closures fall by six and 15. The simulations explicitly include hidden reversals and required free confirmations. |
| [Other goods](../v76-plan/out/unseenY.json) and [buyer replies](../v76-plan/out/replyY.json) | Second calls 129 → 111 of 171. Unsupported actions 15 → 6 of 36. | All 18 removed requests in the first panel had been refused. The second keeps all three free acknowledgments. |
| [Original](out/integrated-source.json) and [distributed](out/integrated-distribution.json) histories | 18 worlds, 540 tasks, 331 orders, 88 justified refusals, 115 missed orders and six open. | All 163 matched groups including 48 earlier recoveries agree. These tests hold proposals fixed. The [earlier history path](out/history-source.json) has its own 329 orders and 117 misses. Neither comparison gives a live score. |
| [Product](out/rank-fresh.json), [permission](out/pay-fresh.json) and [dialogue](out/voice-fresh.json) | All eight budget-sensitive wins remain. Wording stays at 60/87 with 27 valid orders. | The 48 first-authorization cases retain 15 purchases outside scope and six missed grants. [Earlier cancellation and selection](out/inherited.json) are preserved. |
| [Working jobs](out/jobs-source.json) and [distribution jobs](out/jobs-distribution.json) | 191 per path, including 146 direct jobs with 18,328 counted observations and 34 rebuilt evidence records. | Verify 45 controls, 68 earlier panels, 1,692 matched and 1,185 supplemental records per file. [Reachability](out/reachability.json) maps 633 calls to relocated, textually identical statements across 13 traces. [Formula checks](out/formula.json) preserve 2,319 observations. |
| [Payment facts](out/verified.json) and [warning cases](out/warnings-source.json) | 2,232 records in 16 groups and 6,912 grammar facts agree. | There are still 180 repeat attempts in 216 warning cases. The narrower change leaves many other paths exposed. |
| [Timing](out/timing.json), [first](out/clock-busy.json) and [repeat](out/clock-repeat.json) | In both 12-pair series, median increases stayed below 0.19 ms wall and 0.30 ms CPU. | The two action-chain comparisons have median deltas of −2.78 and +1.52 ms wall, −0.07 and +0.68 ms CPU per episode on this host. These observations do not establish a general speed improvement. |

## Audit notes

Three parallel verification processes exited with signal 15. The affected merchant panels, extra checks and incomplete matched work were restarted. The final verifier requires every expected record, compares the physical paths and checks the original scoring rules. A stale response exposed a strict assertion in the first merchant mock. The revised simulator records and rejects a repeated request index on every arm. It never credits that request as a valid purchase. All examined cases now belong to development. Use new cases for the next physical build.
