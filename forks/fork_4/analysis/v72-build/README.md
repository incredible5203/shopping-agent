# fork_4 v72 · Record an acknowledged payment on the delivered order path

December 21, 2026 · [Decision](../../update-plan-agent-v72-2026-12-21.md) · [Control](../../agent_v71.json) · [Reproduction](replay.md) · [Manifest](out/verified.json) · [Archive](../../agent_v72.json)

**Local freeze. Hold release.** The extra payment check requires an ordinary one-item order, a specific conversation with current consent, an intact sequence of non-replayed replies and a definite positive payment record. It prevents a second purchase in that sequence. It cannot infer an invisible refund, complete the order on the merchant's behalf or certify a valid departure.

| Input | Git revision | Bytes | SHA-256 or scope |
| --- | --- | ---: | --- |
| Frozen v71 | `920918267904d87d2b71314272e1bcb2b07a8bad` | 899,883 | `060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12` |
| [v72 decision](../v72-plan/out/verified.json) | `b8822624c669961b2e5f856cf774297efb3f7c58` | | 83 reports, four variants regenerated |
| Working source | `34d003b0c4b034d2f1e96a3b62dde66d3aa8d03d` | 899,959 | `af30da0873eab04eeac942a577806c24aecdc02a30490422471c96f8bd8afb77` |
| Distribution | Same bytes | 899,959 | 40 usable bytes below the exclusive cap |

## Changes

- [Shared guard](../../agent_v72.py#L14194) saves 160 bytes. Repicking, replacement of sold-out goods and completion of an incomplete cart still stop when the ordered steps require a total, a total has been sent and no buyer message remains. No writer or contact allowance changes.
- [View check](../../agent_v72.py#L9447) and [sale check](../../agent_v72.py#L9489) admit the exact additional false finished field only on the delivered, non-receipt predicate. The [dispatcher](../../agent_v72.py#L2028) writes the existing paid step on this path. The earlier view retains its separate stale cart, warning and required-exit logic. This costs 236 bytes. The [order stop](../../agent_v72.py#L2006) and [continuous cart check](../../agent_v72.py#L2016) still govern later requests.
- Six of 1,241 class methods changed and one module function was added. Both [working](out/origin-source.json) and [distribution](out/origin-distribution.json) inventories checked 207 paths and 191 distinct peer hashes with no unexplained unique match. The [first builder](out/gate.json) checked 517 peers. A separate [archive gate](../../dist/gate-v72.json) repeats the comparison. Neither certifies remote acceptance.

## Regression evidence

Both physical files reproduce twelve [decision checks](out/paired.json). The [earlier selection and cancellation probes](out/inherited.json) retain their behavior. The remaining panels overlap. Calling the same controller with a controlled proposal measures its response to that proposal. It does not measure live model accuracy.

| Scope per file | Result |
| --- | --- |
| 191 jobs covering 18,328 counted observations | 146 direct records and 34 reconstructed historical digests checked, with 45 detailed controls. Repeat groups, offer checks and 50 isolated requests per target agree. |
| 1,692 matched records plus 1,185 supplementary records | Preserved. The 68 historical panels agree after binding source identity and checking moved positions. The 2,319 formula cases agree. The 633 relocated calls across 13 traces identify the same source statements. |
| 2,232 financial records across 16 panels | Identical to v71, including 104 ledger, 112 funds, 216 warning and four groups of 48 ordinal records. Facts for all 6,912 grammar cases agree. |
| [61 settlement cases](../v72-plan/out/pay72.json) | 23 supported completions retained, 29 → 22 unsupported requests and 1 → 0 wrong-step requests, 737 simulated model calls. Two sensitivity completions disappear under a silent reversal or a non-consuming failed exit. |
| [72 reply and merchant pairs](../v72-plan/out/payProbe72.json) | 36 completions preserved, 27 → 9 unsupported requests, 9 → 0 wrong-step requests, 873 simulated calls. The [wire controls](../v72-plan/out/wire.json) keep all six stops in 288 total checks. |
| [Loaded timing](out/clock-busy.json) and [repeat](out/clock-repeat.json) | Both alternating 12-pair runs pass the 20 ms median increase threshold. The largest recorded increase was 1.031 ms or less. This excludes real provider latency. |

## Independent challenges on the fixed bytes

1. [Payments and transport](pay.md) · [data](out/pay-fresh.json). In 81 merchant cases plus eight interleaved repetitions, supported completions stay at 24, unsupported purchase requests fall from 42 to 38, and nine unmatched exits and 854 simulated calls remain. One completion disappears on a hidden automatic reversal. Replayed responses, denial metadata, changed terms and shared close actions expose remaining gaps. The merchant refuses unsupported payments. These counts measure requests, not double charges.
2. [Buyer and disclosure](voice.md) · [data](out/voice-fresh.json). Nine holds across 48 states, 65/128 correct selection outcomes and 28/36 correct first permissions are unchanged. In a separate 75 continuations, unsupported requests fall from 38 to 36. Completions fall from 35 to 34 only on an undisclosed reversal. One unmatched exit and 862 calls persist. Extending display or direct permission checks unconditionally loses valid orders or adds exits.
3. [Choice and execution](rank.md) · [data](out/rank-fresh.json). All 88 forced conflicting or unresolved additions reach the cart. For 81 the target and a feasible alternative were already visible. Both selectors find the alternative in all 81, yet 73 of 74 complete plans containing it omit the simulator's required edit verb. A prewrite hold and a schema amendment address different boundaries. V71, source and distribution agree on 18 independent controls. Full 88-case instrumentation ran on the working file with five control samples on the other files. The simulator's operation requirement is a fixture assumption.

An early isolated harness for the inherited checks omitted the new helper. The corrected loader explicitly includes it and both files passed. Equality checks include actual actions, labels, terminal handling and state where recorded. No live evaluation, submission or release took place.
