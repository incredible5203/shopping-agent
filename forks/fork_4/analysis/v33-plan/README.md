# v33 disposable comparison · December 19, 2026

[Decision and rollback](../../update-plan-agent-v33-2026-12-19.md) · [Frozen control](../../agent_v32.json) · [Physical audit](../v32-build/README.md) · [Trial edits](trials.json) · [Reproduction and assertions](replay.md) · [Verified summary](out/verified.json)

The study compares exact v32 bytes with temporary edits. The installed source, distribution and archive stay at v32. Local action replay, simulated shopping and recorded prefixes use different stopping rules. Do not combine their counts or extrapolate a paid score.

## How to read the evidence

* The [selected DI comparison](out/chosen-rows.json) covers the 103 earlier families plus 12 physical-build panels. All 115 control digests are pinned to the [v32 planning comparison](../v32-plan/out/verified.json) or [physical results](../v32-build/out/verified.json). Unchanged cases have the same digest over complete rows, including arguments and trial-specific verdicts. For changed cases follow the before and after keys to the corresponding screening file or the embedded baseline. The first 103 comparisons in the build are also checked directly against the installed v32 source and distribution in [the physical audit](../v32-build/out/verified.json).
* The 14,804 observed pairs include 44 prevented wrong orders. Six families change, 109 do not. The 14 product changes save one request each. On the 30 affected holds, 22 take three extra requests and eight take six. No known supported outcome, correct store order, completion or notice is lost. No additional customer message or order appears. A denied order is only a stopped transmission unless the row also proves a terminal outcome.
* The [DIC comparison](out/trial-rows.json) has 77 changed rows, including 56 changed sequences. Thirty-three rows differ beyond DI. Twelve of these remove a payment attempt, two with unresolved grading. Twenty-one change recorded state only. The [older strict checks](out/trial-legacy.json) reject two changes on the same pair of preservation inputs. [The direct replay](out/retries.json) holds steps, edits and notice fixed and isolates C. [Selected checks](out/chosen-legacy.json) preserve the earlier results. The [initial auxiliary phase-order variation](out/entry-order.json) is kept separately from that repeat.
* Screening has 32 groups with 4,459 observations, and the nine further panels below have 777. The former use existing inputs and the latter include controlled variants and an explicit short-ID control. These are development tests, including their inspected positive and adverse examples. Reserve fresh tests for the actual implementation.

## Edits in this study

| Codes | Behavior under test | Decision |
| --- | --- | --- |
| D, J, U | Retain a known duplicate conflict, keep a prior value after omission, or collapse equal fields | D only. J loses changed products and U loses marked-row successes. |
| G, E, T | Read outside `facts` broadly, only from attributes, or from one nested block | Reject on stale evidence or a missing envelope flag. |
| L, S, X | Short product IDs globally, in direct responses or also in exact four-key responses | Defer. L and X lose six valid cases each. S has no measured gain. |
| I, W | Exact secondary delay or keyword veto | I only. W loses quoted or unrelated text controls. |
| A, Z, H | First contact snapshot, release of end-stage exception or a capacity check | Defer. Supported payments and completion are at risk. |
| K, F, C | Retain payment state, general discontinuation block or a plain-prefix retry restriction | Reject pending proof of reservation, retry and exit semantics. |
| Y | Exact aisle fallback with visible price and assignment checks | Reject. Visible alternatives are incomplete. |
| B, N, P, R | General suffix, quantity and amount check, positive evidence, or additional visible price coverage | Reject. Even R can enable an unseen cheaper-item error. |

## Additional controls

| Panel | Observations | Distinction exercised |
| --- | ---: | --- |
| [Joint](out/custom-joint.json) | 128 | Repeated and changed detail, delay, negation, direct and grouped calls. All singles, pairs and the triple. |
| [Marked](out/custom-marked.json) | 64 | A row-level replay marker despite a current outer response. |
| [Pressure](out/custom-pressure.json) | 48 | Injected accumulated spend at the order reply, no pending charge, one shopper contact and constrained steps. |
| [Billing](out/custom-billing.json) | 129 | Reservation and discontinuation phrasing, terms at different entry points and no-op edits. |
| [Mixed drift](out/custom-drift.json) | 64 | The specifications value can be stale while other carriers continue to reflect the store. |
| [Inverted](out/custom-inverted.json) | 64 | Stale or flagless envelope supplies inconsistent values, including attributes and the top level. Audit store verdicts even for ungraded messages. |
| [Short](out/custom-two.json) and [recognized](out/custom-known.json) | 60 each | Same catalog truth and price choices with different key lengths. Check the [eligibility snapshot](out/eligibility.json) before interpreting a zero delta. |
| [Brief identifiers](out/custom-brief.json) | 160 | Short product keys crossed with a later correction, blank, missing or replayed detail. Count losses separately from gains. |

## Controls outside these panels

The [caller index](out/chosen-audit-index.json), [cost](out/chosen-audit-cost.json), [timing](out/chosen-audit-timing.json), [static checks](out/chosen-check-static.json) and [peer scan](out/chosen-scan.json) apply to the selected hash. [Coverage](out/chosen-audit-coverage.json), [accepted actions](out/chosen-audit-accepted.json), [observed histories](out/chosen-audit-paths.json) and [approval branches](out/chosen-audit-approval.json) separate successful prefixes and counterfactual decisions. Detailed caveats, first failures, rejected alternatives and per-capability acceptance limits are in the [plan](../../update-plan-agent-v33-2026-12-19.md). The trial-prefixed counterparts retain the excluded combination, with its [separate peer scan](out/scan.json).

No outside evaluation, transport to a real store or submission took place. Keep release on hold.
