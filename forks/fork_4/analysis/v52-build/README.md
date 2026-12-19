# fork_4 v52 implementation and freeze evidence

December 19, 2026 · [Confirmed decision](../../update-plan-agent-v52-2026-12-19.md) · [Reproduction](replay.md) · [Verified manifest](out/verified.json) · [First local gate](out/gate.json)

[Source](../../agent.py) at `679b295162a6952425d59360f6647e8d1c42db36` implements UJ from `55c2bc1d6362582df61922717e5e2791d1acd3d4`. The pinned control is [v51](../../agent_v51.py) at `55929da237b3d5de34168f67d9270d99e14de2fe`. Source and [distribution](../../dist/agent.py) are 899,763 bytes each, with SHA-256 `6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c`. The change costs 57 bytes and leaves 236 usable below 900,000. The verifier checks 47 earlier versions, records and mandatory comparisons against the plan commit.

## What changed

[CartGate.message_evidence](../../agent.py#L10849) now follows at most three single-field response mappings or short lists in any order. A two-element list must contain identical values. Scope stays limited to reply, answer, response and value. The existing negative expressions still require a string different from the selected answer. For newly exposed text, the answer must be current and visible at the top level. This protects a stand-alone response that falls back to serialized display. Equal replies can stop this purchase. They cannot grant permission.

A conflict clears consent and binds the denial to this order. The special confirmation path, flat closing exception, global extraction, search, product matching, charge checks, basket ownership, retries and final actions are unchanged. [Runtime.act](../../agent.py#L2454) still handles receipts and consumes quota. Current status alone cannot prove that a replay came from this request. A stopped purchase carries no refusal credit. Revert this method to exact v51 on a lost valid outcome, unexplained stop, false grant, broken duty or unexplained resource regression.

## Physical comparisons

- Each of [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) runs 191 jobs covering 146 retained families with 18,328 overlapping observations, 34 historical comparisons and eleven controls. [31 planning programs](out/panels-source.json) reproduce 49 records per path. The verifier also checks 14 additional comparisons, [570 held-cart controls](out/fresh-source.json), [three group repeats](out/repeat-group-3.json), [six challenge runs of 153 per path](out/repeat-checks.json) and [50 independent repetitions per reference and physical file](out/isolated-request.json).
- [Ordinary replay](out/integrated-source.json) preserves 331 correct orders, 88 justified refusals, 115 missed orders and six open among 540 tasks, plus 163 rejected-group repeats. [Direct hydration](out/history-source.json) preserves 329 orders, 88 justified refusals, 117 missed orders and six open, plus 38 repeats. The tasks overlap. [Saved outputs](out/receipts-source.json) support 65 of 74 complete episodes and 1,146 of 1,254 requests. Nine prefixes stop on the first mismatch. No improvement on historical scores is established.
- The [approved controls](../v52-plan/out/verified.json) include 180 withheld purchases in the v51 development panel, 240 in the depth study, 180 in the separate cases, 30 each in nested, notice and authority cases, and 45 in the quota study. Each path reproduces all 180 scored continuations of the earlier two-turn study. A scripted second answer grants no authority to ask again.

## Independent tests on this hash

The new [control](out/independent52-base.json), [source](out/independent52-source.json) and [distribution](out/independent52-distribution.json) cover 57 shapes, two closing states, one to three request lines and five transport paths. Test thermal label rolls, printers requiring a specific spindle and sets of two USB leads. Include reversals, pause, cancellation, replay flags, changes after approval, unequal and duplicate answers, deeper containers and conditions.

| 1,710 observations per file | v51 | v52 |
| --- | ---: | ---: |
| Correct purchase | 540 | 540 |
| Purchase without sufficient approval under the test labels | 795 | 375 |
| Unfinished | 375 | 795 |

Fourteen shapes account for 30 changes each. All 420 changes suppress just the checkout after one contact. Cart, earlier requests, receipt, selected words, duty and wording match. The other 1,290 observations are identical. These selected disagreements do not estimate their frequency in future races. Unequal replies, unknown fields, conditions, timing and terminal obligations still need separate evidence.

## Repetition and resources

The paired comparisons balance six permutations of v51, source and distribution twice each on eight cases. The original limit uses v6 and is evaluated separately. [First balanced comparison](out/clock-busy.json) · [Repeated offers](out/repeat-offers.json)

The [original controls](out/timing.json) passed twice on each physical path. The limit medians were 0.196 and -1.343 ms on source, -0.244 and -0.379 ms on distribution. The [second balanced comparison](out/clock-repeat.json) measured -0.002 ms CPU and 1.468 ms wall delta per case on source, 0.238 ms CPU and 0.297 ms wall delta per case on distribution. These are local timings. They do not predict remote latency.

The [direct peer check](out/peer-change.json) confirms that the updated fork_2 distribution now matches its v68 archive. The v52 structural comparison changed from 0.272637 to 0.272599. Prompt similarity stayed at 0.630112. The [parallel fork_5 comparison](out/peer-five.json) changed from 0.258104 to 0.258069 with prompt similarity 0.701313. The checks pin the old and new distributions by commit.

**Hold release.** The first local public-corpus comparison passed against 478 peers. Freeze requires another passing comparison of the committed artifact. The operator [reported a v51 rejection](../../../../notes/submissions/fork4-v51-2026-12-19/README.md) after local checks passed. Do not equate local screening with server acceptance. Work stays local until fork4 is public. No paid evaluation, sealed practice, registration or submission.
