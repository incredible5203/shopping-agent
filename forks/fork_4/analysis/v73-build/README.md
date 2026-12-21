# fork_4 v73 · Retain a confirmed payment when the shop explicitly forbids a retry

December 21, 2026 · [Decision](../../update-plan-agent-v73-2026-12-21.md) · [Control](../../agent_v72.json) · [Replay](replay.md) · [Verified manifest](out/verified.json) · [Archive](../../agent_v73.json)

**Local freeze. Hold release.** A positive settlement can be accompanied by a prohibition on retry. The old exact comparison missed that combination. A later unchanged basket write then allowed another payment command. The new comparison recognizes that narrow case without consuming the original seller evidence or changing the price calculation. It neither creates approval nor establishes that a final step was completed.

| Input | Git revision | Bytes | SHA-256 or scope |
| --- | --- | ---: | --- |
| Frozen v72 | `8be54bb26386b373c2ca1688f48553dc8a1c4707` | 899,959 | `af30da0873eab04eeac942a577806c24aecdc02a30490422471c96f8bd8afb77` |
| [Decision](../v73-plan/out/verified.json) | `5e914ee8049617af449b1dd9a4562447bc60dafd` | 899,977 | AR selected from eight variants |
| Working source | `7a5423d32b2b4bd7d9bebcd763b1228781993307` | 899,977 | `c630a386f5f8aea2e03c7e647987e4e3f88933bb8a541a2b014a54d0f424b730` |

## Implementation boundary

- [Reply fields and the comparison helper](../../agent_v73.py#L1617). Six exact-set checks and one subset check keep their original operators and individual value tests. The immutable set saves 219 bytes. The payment change costs 237 bytes. All 1,241 class methods remain. Only `Runtime.act`, `Runtime.wire_reply`, `Runtime.current_supply_reply`, `CartGate.grouped_reply` and `Ending.recorded` differ. There are 22 usable bytes.
- [Delivered sale](../../agent_v73.py#L2026). Only the proven three-step edit, permission and purchase sequence with the full public opening can compare a copy of the receipt after removing a literal Boolean retry denial and an optional strictly positive integer retry fee. [Payment recognition](../../agent_v73.py#L9636) still requires a positive supported shape. False alone, a Boolean fee, a zero fee, an unrecognized status and extra keys cannot stand in for payment. Neither buyer text nor merchant instructions grant new authority.
- [Cart continuity](../../agent_v73.py#L2021). Compare both the new observation and the prior cart to the unchanged expected line, quantity, unit, money and payable total. A different edit, stale step or changed terms does not refresh the marker. [The existing stop](../../agent_v73.py#L2011) controls the next order. The original observation, all receipts, the message path, cancellation, retry policy and termination tools remain available for the other checks. Positive fees in the **initial** cart still participate in the charge calculation.

## Verification on both physical files

| Evidence | Result |
| --- | --- |
| [First comparison](out/gate.json) and [local inventory](out/origin-source.json) | 518 compared in the shared builder. Each inventory covers 208 entries and 192 distinct peer hashes with no unexplained unique match. The [archive gate](../../dist/gate-v73.json) comes from an independent pass. |
| [Working jobs](out/jobs-source.json) and [distribution jobs](out/jobs-distribution.json) | 191 jobs per file, 18,328 counted observations in 146 jobs, 45 controls. Rebuilt 34 retained records from pinned prior inputs, compared the other 146 by digest and checked 68 historical panels per file. |
| [Matched panels](out/verified.json) and [execution locations](out/reachability.json) | 1,692 matched records plus 1,185 further comparisons per file. 13 public traces match after statement checks and relocation of 736 positions. All 2,319 formula observations agree. |
| Financial and permission controls | 2,232 overlapping records in 16 panels, including 104 ledger, 112 funds, 216 warnings and four sets of 48 ordinal records. No differences from v72. The 6,912 grammar facts agree. The historical warning set still has 180 repeat attempts. |
| [Physical decision checks](out/paired.json) and [inherited cases](out/inherited.json) | All 16 decision comparisons reproduced on each file. The 72 paraphrase/merchant cases preserve 36 supported completions, 9 unsupported attempts, zero wrong-step actions and 873 simulated calls. The earlier choice and cancellation comparisons also agree. |
| [Loaded timing](out/clock-busy.json) and [repeat](out/clock-repeat.json) | Largest median wall increase across both 12-pair tests was 1.69 ms. The largest CPU increase was 0.41 ms. Both are below the 20 ms review threshold. |

One preliminary rank harness still addressed the moving working file for the v72 reference. It now resolves that control to the pinned archive. A later run of the 9-step acknowledgment control differed in the separate C diagnostic. The truncated diagnostic did not retain the complete differing trace. Repeating the exact check reproduced the original ordered digest, including all simulated prompts, and the final two physical matrices matched. Prior [concurrent prompt checks](../v73-plan/out/schedule73.json) demonstrate a possible scheduling effect. They cannot prove the cause of that incomplete log. No digest tolerance was introduced.

## New challenges on the fixed bytes

1. [Payments](pay.md) · [evidence](out/pay-fresh.json). 103 cases and five interleaved repetitions per variant. Unsupported payment commands fall from 60 to 57, with exact changes on a flask, helmet and keyboard sale. Supported resolutions remain 26, with 1,056 simulated calls. The silent reversal remains a separate successful sensitivity here. A paid but incomplete session is still incomplete. Fourteen unrequested exits remain.
2. [Choice and permission](voice.md) · [evidence](out/voice-fresh.json). Both physical files and v72 agree on 65/128 prior choice cases, 87/172 fresh cases and 19/24 permission labels. All 12 legitimate corrections retain the same messages and orders. Public delivery and total conditions, reported speech and multi-turn corrections require separate treatment.
3. [Cart changes](rank.md) · [evidence](out/rank-fresh.json). All eight recorded successes in the affected subset replay correctly. A rigid new proposal script fails on all 56. A responding script can recover 56 with a reminder, yet still buys a contradictory row in a fresh control. A stricter preview recovers 55 and costs 523 additional bytes. These trials measure controller responses to supplied proposals. No autonomous race improvement follows from those counts.

The [540 historical verdicts](../v73-plan/out/more73.json) still include 331 correct orders, 88 correct refusals, 115 missed orders and six unfinished episodes. The sets above overlap and have different oracles. No live inference, paid evaluation, registration or submission was performed.
