# fork_4 v54 implementation and freeze evidence

December 20, 2026 · [Confirmed decision](../../update-plan-agent-v54-2026-12-19.md) · [Reproduction](replay.md) · [Verified manifest](out/verified.json) · [First local gate](out/gate.json)

[Source](../../agent.py) at `33d98213d5bf26176f9bd58cdb57a8cf9dae2b63` implements LM from `71b7d20e13b0740214dbdc847d171edab2a748e9`. The pinned control is [v53](../../agent_v53.py) at `745121631d882b369f0f4591baf94303bf0cf90d`. Source and [distribution](../../dist/agent.py) are 899,834 bytes each, with SHA-256 `ef8d07fcf418a8afb748a46eb58de87ee9b78f5700cc086e6e4012a98f16da3b`. The change costs 14 bytes and leaves 165 usable below 900,000. The verifier checks 49 earlier versions and their records.

## What changed

[CartGate.message_evidence](../../agent.py#L10849) gives each reply field a budget of eight leaves. Each nonempty list or response mapping divides the remaining allowance equally among its children with integer division. Descent stops at three levels. A container outside the allowance remains a non-string and cannot supply agreement. For example, a pair with branches of lengths five and one fails the four-per-child check. The [shape experiment](../v54-plan/out/shape.json) measures at most eight leaves and 25 visited nodes per field.

At least one recognized field must consist wholly of independent vetoes. Scope stays limited to reply, answer, response and value. The vetoes can differ in wording. Newly exposed text still requires a current answer visible at the top level, different from the veto. This protects the stand-alone serialized display fallback. Nested content cannot grant permission.

A conflict clears consent and binds the denial to this order. The special confirmation path, flat closing exception, global extraction, search, product matching, charge checks, basket ownership, retries and final actions are unchanged. [Runtime.act](../../agent.py#L2454) still handles receipts and consumes quota. Current status alone cannot prove that a replay came from this request. A stopped purchase carries no refusal credit. Revert this method to exact v53 on a lost valid outcome, unexplained stop, false grant, broken duty or unexplained resource regression.

## Physical comparisons

- Each of [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) runs 191 jobs covering 146 retained families with 18,328 overlapping observations, 34 historical comparisons and eleven controls. [42 planning programs](out/panels-source.json) reproduce 62 records per path. The verifier also checks 14 additional comparisons, [570 held-cart controls](out/fresh-source.json), [three group repeats](out/repeat-group-3.json), [six challenge runs of 153 per path](out/repeat-checks.json) and [50 independent repetitions per reference and physical file](out/isolated-request.json).
- [Ordinary replay](out/integrated-source.json) preserves 331 correct orders, 88 justified refusals, 115 missed orders and six open among 540 tasks, plus 163 rejected-group repeats. [Direct hydration](out/history-source.json) preserves 329 orders, 88 justified refusals, 117 missed orders and six open, plus 38 repeats. The tasks overlap. [Saved outputs](out/receipts-source.json) support 65 of 74 complete episodes and 1,146 of 1,254 requests. Nine prefixes stop on the first mismatch. No improvement on historical scores is established.
- The [approved controls](../v54-plan/out/verified.json) include 240 additional withheld purchases among [1,890 v53 cases](../v54-plan/out/study53-LM.json). In the [tight-quota study](../v54-plan/out/close-LM.json), 135 purchases without approval become 90 open tasks and 45 missed purchases. These cases use 45 more contacts and 45 fewer steps in total. The two follow-up studies preserve 180 and 210 correct purchases. A scripted second answer grants no authority to ask again.

## Independent tests on this hash

The new [control](out/independent54-base.json), [source](out/independent54-source.json) and [distribution](out/independent54-distribution.json) cover 77 shapes, two closing states, one to three request lines and five transport paths. Products include packs of bookbinding needles, a press and linen cord by the yard. The probes vary the number and order of replies, depth, scope, withdrawal wording, replay flags, price, currency, quantity and closing obligations.

| 2,310 observations per file | v53 | v54 |
| --- | ---: | ---: |
| Correct purchase | 570 | 570 |
| Purchase without sufficient approval under the test labels | 1,275 | 585 |
| Unfinished | 465 | 1,155 |

All 690 changes suppress just the checkout after one contact, including 60 cases marked as replayed. Cart, earlier requests, receipt, selected words, duty and wording match. The other 1,620 observations are identical. These selected disagreements do not estimate their frequency in future races. Mixed answers, unrecognized fields, conditions, unequal branches, timing and terminal obligations still need separate evidence.

## Repetition and resources

The paired comparisons balance six permutations of v53, source and distribution twice each on eight cases. The original limit uses v6 and is evaluated separately. [First balanced comparison](out/clock-busy.json) · [Repeated offers](out/repeat-offers.json)

The [original controls](out/timing.json) passed twice on each physical path. The limit medians were 11.228 and 1.687 ms on source, 2.648 and 0.867 ms on distribution. The [second balanced comparison](out/clock-repeat.json) measured 0.301 ms CPU and -0.263 ms wall delta per case on source, 0.182 ms CPU and 0.171 ms wall delta per case on distribution. These are local timings. They do not predict remote latency.

The [pinned comparison](out/peer-change.json) checks two concurrent distribution changes between the plan and `d65a1f05ff925142e464b49e90ba293eacd563a8`. The structural scores change from 0.272325 to 0.272081 for fork_2 and from 0.258054 to 0.258141 for fork_5. Prompt scores remain 0.630112 and 0.701313 respectively. The second gate checks the current public inventory again.

**Hold release.** The first local public-corpus comparison passed against 480 peers. Freeze requires another passing comparison of the committed artifact. The operator [reported a v51 rejection](../../../../notes/submissions/fork4-v51-2026-12-19/README.md) after local checks passed. Do not equate local screening with server acceptance. Work stays local until fork4 is public. No paid evaluation, sealed practice, registration or submission.
