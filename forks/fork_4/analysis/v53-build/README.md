# fork_4 v53 implementation and freeze evidence

December 19, 2026 · [Confirmed decision](../../update-plan-agent-v53-2026-12-19.md) · [Reproduction](replay.md) · [Verified manifest](out/verified.json) · [First local gate](out/gate.json)

[Source](../../agent.py) at `6afc1580d01677bafd0f256d0c5bb281824f8ea4` implements LD from `db9f7fe446c98c6b54e3d83cfce6d547216159b8`. The pinned control is [v52](../../agent_v52.py) at `c9b27a2f50f9f499ecc09acad37580b76122a0a2`. Source and [distribution](../../dist/agent.py) are 899,820 bytes each, with SHA-256 `df42f29b7e52b1ecef632e656bcb05dfa4eb20d1b2d3e162f8088e46a85ae1cf`. The change costs 57 bytes and leaves 179 usable below 900,000. The verifier checks 48 earlier versions, records and mandatory comparisons against the plan commit.

## What changed

[CartGate.message_evidence](../../agent.py#L10849) now follows up to three levels of nonempty lists and response mappings with at most two entries each. Every leaf in at least one such field must independently match a veto. The leaves can use different expressions. Scope stays limited to reply, answer, response and value. The existing negative expressions still require a string different from the selected answer. For newly exposed text, the answer must be current and visible at the top level. This protects a stand-alone response that falls back to serialized display. Agreement on refusal can stop this purchase. These fields cannot grant permission.

A conflict clears consent and binds the denial to this order. The special confirmation path, flat closing exception, global extraction, search, product matching, charge checks, basket ownership, retries and final actions are unchanged. [Runtime.act](../../agent.py#L2454) still handles receipts and consumes quota. Current status alone cannot prove that a replay came from this request. A stopped purchase carries no refusal credit. Revert this method to exact v52 on a lost valid outcome, unexplained stop, false grant, broken duty or unexplained resource regression.

## Physical comparisons

- Each of [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) runs 191 jobs covering 146 retained families with 18,328 overlapping observations, 34 historical comparisons and eleven controls. [35 planning programs](out/panels-source.json) reproduce 54 records per path. The verifier also checks 14 additional comparisons, [570 held-cart controls](out/fresh-source.json), [three group repeats](out/repeat-group-3.json), [six challenge runs of 153 per path](out/repeat-checks.json) and [50 independent repetitions per reference and physical file](out/isolated-request.json).
- [Ordinary replay](out/integrated-source.json) preserves 331 correct orders, 88 justified refusals, 115 missed orders and six open among 540 tasks, plus 163 rejected-group repeats. [Direct hydration](out/history-source.json) preserves 329 orders, 88 justified refusals, 117 missed orders and six open, plus 38 repeats. The tasks overlap. [Saved outputs](out/receipts-source.json) support 65 of 74 complete episodes and 1,146 of 1,254 requests. Nine prefixes stop on the first mismatch. No improvement on historical scores is established.
- The [approved controls](../v53-plan/out/verified.json) include 510 withheld purchases in the paired-field panel, 120 across field positions, 60 in two-turn scenarios, 30 each in cross and separate cases, and 150 in the v52 study. In the tight-quota study, 135 unsafe purchases become 90 open tasks and 45 missed purchases. These cases use 45 more contacts and 45 fewer steps in total. Preserve all 180 scored continuations of the older two-turn study. A scripted second answer grants no authority to ask again.

## Independent tests on this hash

The new [control](out/independent53-base.json), [source](out/independent53-source.json) and [distribution](out/independent53-distribution.json) cover 63 shapes, two closing states, one to three request lines and five transport paths. Products include paired brass nozzles, water valves with a replaceable seat and irrigation tube sold by the metre. Include reversals, pause, cancellation, replay flags, price, currency or quantity changes, conflicting and duplicate answers, deeper containers and conditions.

| 1,890 observations per file | v52 | v53 |
| --- | ---: | ---: |
| Correct purchase | 540 | 540 |
| Purchase without sufficient approval under the test labels | 945 | 585 |
| Unfinished | 405 | 765 |

Twelve shapes account for 30 changes each. All 360 changes suppress just the checkout after one contact. Cart, earlier requests, receipt, selected words, duty and wording match. The other 1,530 observations are identical. These selected disagreements do not estimate their frequency in future races. Larger groups of replies, unknown fields, conditions, timing and terminal obligations still need separate evidence.

## Repetition and resources

The paired comparisons balance six permutations of v52, source and distribution twice each on eight cases. The original limit uses v6 and is evaluated separately. [First balanced comparison](out/clock-busy.json) · [Repeated offers](out/repeat-offers.json)

The [original controls](out/timing.json) passed twice on each physical path. The limit medians were 0.219 and 0.806 ms on source, 0.255 and 0.248 ms on distribution. The [second balanced comparison](out/clock-repeat.json) measured -1.063 ms CPU and -0.976 ms wall delta per case on source, -1.603 ms CPU and -1.623 ms wall delta per case on distribution. These are local timings. They do not predict remote latency.

The [pinned peer comparison](out/peer-change.json) checks the concurrent fork_2 v69 distribution against its archive and the earlier distribution. The v53 structural score moves from 0.272591 to 0.272328 and the prompt score stays at 0.630112. The second local gate includes the new peer.

**Hold release.** The first local public-corpus comparison passed against 479 peers. Freeze requires another passing comparison of the committed artifact. The operator [reported a v51 rejection](../../../../notes/submissions/fork4-v51-2026-12-19/README.md) after local checks passed. Do not equate local screening with server acceptance. Work stays local until fork4 is public. No paid evaluation, sealed practice, registration or submission.
