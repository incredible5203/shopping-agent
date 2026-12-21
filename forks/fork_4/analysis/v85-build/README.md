# fork_4 v85 · Keeping an existing purchase hold

December 21, 2026 · [Decision](../../update-plan-agent-v85-2026-12-21.md) · [Manifest](out/verified.json) · [Rebuild and verify](replay.md) · [State checks](physical.md) · [Decision checks](properties.md) · [Independent visits](challenge.md)

In [432 new scripted visits](out/novel.json) v85 prevented 112 wrong orders and preserved all 168 supported purchases. **152 wrong orders remain.** Success here means agreement with the scripted buying decision and closure. An exit can still leave an informational question unanswered. The panels overlap and do not estimate a race score.

## Version and change boundary

| Evidence | Git reference | Bytes and SHA-256 |
| --- | --- | --- |
| [v84](../../agent_v84.py) | cc5ba69ae0a4a67f42917a3f7bae66c8be04433b | 899,972 · 3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f |
| [Approved trial](../v85-plan/out/verified.json) | a4a45536199c0ceb1d1c22a57683b39145d60d50 | 899,829 · 687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6 |
| [v85](../../agent_v85.py) | Source b026e1d720878c6720fa60035192c466555843ca · [Build commit](../../agent_v85.json) | 899,829 · 687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6 |

There are 170 usable bytes under the exclusive 900,000 ceiling. [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) passed 217 comparisons each against 202 distinct peer hashes with zero unexplained matches. The [build gate](out/gate.json) and [separate inventory](../../dist/gate-v85.json) each compared 527 records. Local checks cannot establish service acceptance.

Only two of 1,242 methods change. [Runtime.act](../../agent_v85.py#L1954) binds the existing step list once. [All 56 sites](out/step-alias.csv) still operate on that list, including 44 length reads, five iterations, four index accesses, two enumerations and the append at line 2270. The initializer at line 1722 remains the only assignment to the attribute. [Traced calls](../v85-plan/out/paths.json) check list identity during execution. Replacing the list in a future callback would invalidate this optimization.

[HrCore.deferred_offer](../../agent_v85.py#L16431) consults the prior hold only after an adjacent follow-up matches SKU, title, color, price and currency and passes the existing question check. It advances the matching subject before returning. A short courtesy response or a question about dimensions, a lower price or delivery keeps the hold. A new named offer, changed identity, skipped contact or explicit instruction still takes the existing path. Restricted replies retain their restricted subject. No new approval, price or delivery authority is granted.

## Verification

[Each physical file](out/properties.json) exercised all 43 planning jobs. The 54 deterministic outputs agree with the trial. Independent [source timing](out/cpu-source.json) and [distribution timing](out/cpu-distribution.json) stayed below the 20 ms median increase threshold. The [8,448 sequences](../v85-plan/out/ledger.json) preserve prior holds, financial state and subject updates while adding 832 holds. No change in the human contact count or lost supported order was observed in the following comparisons.

| Panel | Correct v84 → v85 | Supported | Wrong orders left | Simulated calls v84 → v85 |
| --- | ---: | ---: | ---: | ---: |
| [Transfer](../v85-plan/out/transfer.json) | 248 → 320 / 416 | 128 | 96 | 3,840 → 3,852 |
| [Short budget](../v85-plan/out/reserve.json) | 144 → 156 / 216 | 72 | 60 | 1,932 → 1,935 |
| [Continuation](../v85-plan/out/continuity.json) | 56 → 88 / 104 | 48 | 16 | 978 → 986 |
| [Other products](../v85-plan/out/independent.json) | 120 → 216 / 360 | 120 | 144 | 3,564 → 3,556 |
| [Renew or release](../v85-plan/out/reset.json) | 72 → 144 / 144 | 72 | 0 | 1,632 → 1,584 |
| [Previous store panel](out/channels.json) | 200 → 248 / 320 | 128 | 72 | 3,068 → 3,076 |
| [New store panel](out/novel.json) | 168 → 280 / 432 | 168 | 152 | 4,200 → 4,196 |

In the new panel 28 gains each came from direct, stamped, legacy and tight cases. The metadata and mixed variants gained zero. Of the 152 residuals, 88 occur in those two formats, 16 concern the first reply and 48 concern a later paraphrase. These are disjoint buckets by format first. Some cases combine causes. All 888 contacts, message texts and preceding actions match. On corrected exits 20 visits used one more simulated model call and 24 saved one. All 432 closed. An additional request can consume a scarce final slot. The [meter](../v85-plan/out/meter.json) records the affected request paths.

## Preserving previous checks

* [Field and function index](out/inventory.json) covers 1,441 functions, 695 fields, 20,682 bindings, 5,331 field accesses, 6,084 receiver references and 5,853 possible calls. [Paired records](out/paired.json) identify only two changed dependency rows and two field summaries. The static index assigns the aliased append to a possible mutation. The alias audit restores the writer explicitly. [Observed calls](out/observed_calls.csv) cover selected paths.
* A previous checker expected 48 correct decisions per store. [Each store](out/recheck-visitsY.json) now reaches 52 of 73. Four additional paths per store end after two questions, with ten calls. [Three mixed acknowledgments](out/recheck-multiY.json) show the same transition. The original expectations still apply to v84. Three wrapper hashes already differ from the v77 baseline. Reconstructing [the v84 control](../v85-plan/out/terms.json) confirms identical v84 and v85 terms, paths and counts. The mapping job consumes search results and runs after search. Interrupted jobs were restarted and their outputs checked before archiving.
* [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each cover 191 jobs with 18,328 observations, including 146 direct records and 34 rebuilt controls. [Retained panels](out/panels-source.json) and [integrated tasks](out/integrated-source.json) preserve 331 orders, 88 justified refusals, 115 misses and six unfinished single tasks. Grouped tasks retain 48 orders, 109 misses and six open outcomes. The verifier maps all 16,693 prior source lines and checks 651 relocated trace references. The [360 earlier decisions](out/decisions.json) remain at 236 correct. [Veto](out/veto.json), [permission](out/pay-fresh.json) and [ranking](out/rank-fresh.json) remain separate controls.

This archive is local. No live evaluation, submission or release took place.
