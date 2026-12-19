# fork_4 v51 implementation and freeze evidence

December 19, 2026 · [Confirmed decision](../../update-plan-agent-v51-2026-12-19.md) · [Reproduction](replay.md) · [Verified manifest](out/verified.json) · [First public check](out/gate.json)

[Source](../../agent.py) at `acfb3bf9b65a0c364512992b9623c80d7bb6129e` implements RSCY from `8cfbd7b993bf53ba7f8c0ffd861e60eb82db5039`. The pinned control is [v50](../../agent_v50.py) at `746019631a833ce1305242321fb3cbf3e94532ee`. Source and [distribution](../../dist/agent.py) are 899,706 bytes each, with SHA-256 `9390961a62879ca81cbb642f9dd8a396066434588105fb735a8f41a55148ccae`. The change costs 331 bytes and leaves 293 below the strict ceiling. Verify all 46 earlier versions, records and mandatory checks against the plan commit.

## What changed

Only [CartGate.message_evidence](../../agent.py#L10849) changes. It inspects recognized response fields when one selected answer conflicts with a second explicit denial, cancellation or wait. It can unwrap a single-element list and then a one-key response mapping. A newly unwrapped string requires the existing current flag and selected words equal to a top-level value. This last requirement protects the later handling of a stand-alone negative whose fallback display is the serialized observation.

The reader clears consent and sets the denial key for this order before any grant. It cannot grant an order from newly recognized text. The special confirmation exclusion, flat closing exception, global text extraction, search, product matching, charge checks, basket ownership, retries and final actions retain their implementations. [Runtime.act](../../agent.py#L2454) still owns receipt validation and quota consumption. The current flag alone cannot establish that a replay came from this request. A stopped purchase carries no refusal credit. Revert the method to exact v50 on a lost valid outcome, unexplained stop, false grant, broken duty or unexplained resource regression.

## Physical comparisons

- Each of [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) runs 191 jobs covering 146 retained families with 18,328 overlapping observations, 34 historical comparisons and eleven controls. [27 planning programs](out/panels-source.json) reproduce 44 records on each path. The verifier also checks 14 additional comparisons, [570 held-cart controls](out/fresh-source.json), [three group repeats](out/repeat-group-3.json), [six challenge runs of 153 per path](out/repeat-checks.json) and [50 independent repetitions per reference and physical file](out/isolated-request.json).
- [Ordinary replay](out/integrated-source.json) preserves 331 correct orders, 88 justified refusals, 115 missed orders and six open among 540 tasks, plus 163 rejected-group repeats. [Direct hydration](out/history-source.json) preserves 329 orders, 88 justified refusals, 117 missed orders and six open, plus 38 repeats. The tasks overlap. [Saved outputs](out/receipts-source.json) support 65 of 74 complete episodes and 1,146 of 1,254 requests. Nine prefixes stop on the first mismatch. No improvement on historical scores is established.
- The [approved controls](../v51-plan/out/verified.json) require 210, 150, 30, 30, 15 and 45 purchases withheld in the nested, closing, cross-check, follow-up, delivery and prior build panels respectively. Both physical files reproduce the exact observations including 180 credited continuations in the two-turn experiment. Never infer permission to ask a customer again from a scripted reply.

## Independent tests on this hash

The new [control](out/independent51-base.json), [source](out/independent51-source.json) and [distribution](out/independent51-distribution.json) exercise 48 response shapes, two closing states, one to three request lines and five transport paths. The catalog pairs a half-metre hose with two-pack compatible fittings and sleeves of three inserts. Vary affirmative text, reversed fields, withdrawal, pause, replay markers, damaged envelopes, product text, history, deeper containers and multi-answer values.

| 1,440 observations per file | v50 | v51 |
| --- | ---: | ---: |
| Correct purchase | 510 | 510 |
| Purchase without sufficient approval under the test labels | 765 | 405 |
| Unfinished | 165 | 525 |

Twelve shapes account for 30 changes each. All 360 changes suppress just the checkout after one contact. Cart, earlier requests, receipt, selected words, duty and wording match. The other 1,080 observations are identical. A test flag marks approval as unavailable for unresolved conditions. These deliberate disagreements do not estimate their frequency in future races. Depth, unequal answers, case, metadata, conditions and flat answers at closing still need separate evidence.

## Resource exception and repeats

The first source [limits attempt](first-limits.log) tripped the seven-pair 20 ms median check under heavy concurrent work. The upstream assertion did not print the value. Preserve that failure. No time threshold or result check was relaxed. [A supplementary comparison](out/clock-busy.json) balanced all six orders of v50, source and distribution twice across the same eight probes. At one-minute load around 85, the paired median CPU deltas were +0.069 and +0.238 ms per case and wall deltas were −10.793 and −9.763 ms. All outcomes were identical. These paired clocks compare against v50. The original limit uses v6 and is evaluated separately.

The [original controls](out/timing.json) passed twice on each physical path. The limit medians were -0.011 and 0.978 ms on source, 0.379 and 0.001 ms on distribution. The [second balanced comparison](out/clock-repeat.json) measured -0.284 ms CPU and -0.658 ms wall delta per case on source, 0.234 ms CPU and 0.236 ms wall delta per case on distribution. These are local timings. They do not predict remote latency.

The initial source [garment simulation](first-offers.log) also reported a KeyError inside the simulated model. The distribution completed this job. An isolated retry and [two more runs per file](out/repeat-offers.json) reproduced the complete pinned observations. The first log does not identify the missing key. The failure remains unexplained. No network model ran.

**Hold release.** The first public comparison passed against 476 peers. Freeze requires another passing comparison of the committed artifact. No paid evaluation, sealed practice, registration or submission.
