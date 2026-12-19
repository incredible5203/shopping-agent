# fork_4 v33 physical verification · December 19, 2026

[Plan](../../update-plan-agent-v33-2026-12-19.md) · [Edits](../v33-plan/trials.json) · [Physical audit](out/verified.json) · [Commands](replay.md)

The [v32 reference](../../agent_v32.json) is pinned at `3cab69e375153bd35434d2568a07e93818df58da`. The plan commit is `8b5047443a1cdea8378f1537ab3bf6f16bd4776a`. [Working source](../../agent.py) at `571ad5a61795577e26afa40a5d8ee2501ccd9cb3` and [distribution](../../dist/agent.py) reproduce the DI candidate exactly, 898,327 bytes, SHA-256 `bb8755ebbc554e2e62f0c48e377e67da2c4bbc7be5d9da720470f08e1e6a6a3a`. The exclusive size bound leaves 1,672 usable bytes.

* D preserves a previously established conflict in `CartLines.field_details` when a full same-category row repeats that same conflicting value. The comparison is nonblank, trimmed and case-folded. It excludes deferred and refresh paths and a marked replay row. The v32 repair of corroborating corrections remains intact.
* I extends the existing secondary reply veto in `CartGate.message_evidence`. It covers waiting until the shopper responds or has confirmed, approved or replied. It preserves the order question, no-end-duty and acknowledgement checks. It adds no permission source.
* [Source index](out/index-source.json) and [distribution index](out/index-distribution.json) agree. Only these two methods change. No new method or persistent state appears. The excluded payment trial C is absent.

## Physical paths and retained results

Each file runs in a separate interpreter for every job. [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each cover 174 jobs comprising 115 families, 34 historical drivers and 25 diagnostic and regression checks. Each family must reproduce the [pinned result](../v33-plan/out/verified.json), including its command arguments, captured text, completion and cost where recorded. The [full selected rows](../v33-plan/out/chosen-rows.json) contain all differences on the 14,804 comparisons. Of these, 44 wrong purchases are stopped, 14 by product checks and 30 by customer holds. No supported or store-correct outcome is lost. The 30 holds add 114 scripted requests and the 14 product cases save 14. They are overlapping inputs, not an estimate of live performance.

The nine additional [planning panels](../v33-plan/README.md) reproduce all 777 observations on each path. The historical rejection, six prior differences, two [prefix differences](../v33-plan/out/chosen-audit-prefix.json) and 155 flags remain explicit. The [decision panel](out/panels-source.json) retains 504 correct decisions out of 511 graded in 523 observations, 211 supported purchases, zero prohibited orders in this panel and 2,367 scripted calls. The [attempted](../v33-plan/out/chosen-audit-coverage.json) and [accepted](../v33-plan/out/chosen-audit-accepted.json) historical boundaries preserve all 283 purchases and 88 justified refusals from the earlier 540 v26 tasks. The separate [history comparison](../v33-plan/out/chosen-check-history.json) matches 65 of 74 through the recorded endpoint, including all 44 credited histories. No transcript continues beyond a changed model request.

## Independent observations after pinning the hash

The new fixtures use the existing shopping and transport drivers. Each observation replays v32 and each physical v33 path with the same inputs and grading. Supported totals below are unchanged. Where a store verdict exists it is also checked independently of the supported label. All 1,017 observations agree between v33 paths.

| Panel | Rows | Wrong v32 → v33 | Supported | Additional check |
| --- | ---: | ---: | ---: | --- |
| [Drawer pulls](out/fresh-plates.json) | 176 | 28 → 24 | 72 | Grouped and direct reads. Three matching carriers, corrections, partial and changed categories, row-level replay and disagreement. |
| [Same store with short IDs](out/fresh-compact.json) | 176 | 46 → 46 | 72 | Same values and product names. Two-character keys still bypass the named evidence path. |
| [Reply at order](out/fresh-later.json) | 208 | 64 → 48 | 40 | 156 complete on both sides, 260 shopper messages each, 2,060 → 2,120 requests. |
| [First contact](out/fresh-initial.json) | 208 | 48 → 36 | 30 | 168 complete on both sides, 258 messages each, 1,856 → 1,904 requests. 156 have a normative label. |
| [Tight spend](out/fresh-limits.json) | 48 | 24 → 0 | 24 | 48 complete, 272 requests each. Spend unchanged at each injected balance. |
| [Charge and reply](out/fresh-price.json) | 72 | 6 → 0 | 4 | An exact delay changes six cases. The changed charge, explicit denial and delivery-specific wording controls are unchanged. |
| [Reserved goods](out/fresh-conditions.json) | 129 | 14 → 14 | 87 | Same 15 completions, 969 requests, retries, bodies and terminal actions. |

The initial fixture assumed one order question in every first-contact case. On v32 a preference question with “Do not place this order yet.” in the first field had no order question. Without an end duty it declined immediately. With that duty it stopped after the question and remained unfinished. The second fixture check detected the latter. The final assertion requires exactly these two exceptions, zero purchases and the original terminal states on both paths. All 52 preference-first rows stay ungraded and byte-equivalent. No exception was applied to the order-contact test.

The order-contact changes add three requests in 12 cases and six in four cases. First-contact changes add three in eight cases and six in four cases. These are USD 0.009 and USD 0.0072 at the scripted rate, respectively. The panels overlap. The pressure cases inject 45,300, 46,900, 48,500 or 48,855 microdollars of cumulative spend with no pending liability and limits of three, five or nine actions. No case exceeds 48,855 microdollars. These simulated prices and local timings do not predict live charges.

## Gate, resources and rollback

[The shared gate](out/gate.json) passed 445 peer comparisons with maximum unpublished structural and prompt Jaccards of 0.410217 and 0.757817. [Source](out/static-source.json) and [distribution](out/static-distribution.json) each recorded 135 team comparisons, no unexplained matches, 1,378 of 1,378 statically reachable methods and no new collision or unreachable method. The audit checks the previous 28 archives, their records and applicable gates against the planning commit.

Eight paired rounds on 21 inputs have matching decisions. Median CPU and elapsed deltas per case are −0.7068 and −0.7420 ms on [source](out/timing-source.json), +2.2214 and +2.9553 ms on [distribution](out/timing-distribution.json). The [separate](out/limits-source.json) [resource checks](out/limits-distribution.json) measure +0.7885 and −0.1275 ms. All are within the 20 ms review limit. Local timing variability precludes a speed claim.

A future loss of a legitimate same-product correction requires isolating D first. For a changed customer message, invalid hold or unexplained extra cost, isolate I first. Keep both v32 repairs intact. Preserve every archive and recheck all crossed cases before accepting a new combination. Freeze locally only. First-contact authority, mandatory notices, missing product facts, payment status, retry and exit contracts and missed purchases remain unresolved. No paid run, outside registration or submission.
