# fork_5 v47 · 20 December 2026

[Version](../../agent_v47.py) · [Manifest](../../agent_v47.json) · [Decision](../../update-plan-agent-v47-Codex-2026-12-20.md) · [Study](../v47-plan/README.md) · [Source checks](source.json) · [Common build](gates.json) · [Independent inspection](audit.json)

Decision `381a0fb73f427188ee479cabde7b02bcd6482f34` selected NGJL. Implementation `97c714aed123425be395054023b5cc7993c18774` is 898,211 bytes with SHA-256 `4cc4d4a658ce4215f0b9a84315415c9a08d72446bf14553da48f853ebd037ef3`. The strict 900,000-byte limit leaves 1,788 usable bytes or 1,699 after the 89-byte historical insertion. All earlier numbered files and records remain intact.

## Changes and boundaries

* [CartGate.property_conflict](../../agent_v47.py#L11420) recognizes “I will only accept products sold by …” with one to three alphabetic words and a matching visible seller. It keeps existing sentence, owner, quantity and property checks. A preference or a conditional statement does not establish this restriction.
* An exact zero in integer or floating form rules out the row under the seller check. [Loom.carry_out](../../agent_v47.py#L16021) preserves all other opening checks. A floating zero can clear an early gap only if the stored row count agrees and every probe is decidable. The change excludes Boolean, positive floating and fractional stock.
* On at most twelve rows the existing cheaper alternative test can also use an equal positive price. The raw amounts must agree under `price`. The same requested line must contain both a verified fit and a strictly cheaper, definitely incompatible offer. Neither a different product nor a hidden cheaper seller supplies that evidence. Secondary probes cannot recurse. The [workload checks](../v47-plan/probes.csv) cover 6, 12, 13, 24 and 48 rows.
* Shorter indentation between Interview and Chains saves 1,994 bytes. Syntax trees and 2,036 compiled units agree for that isolated change. Only the two functions above differ semantically. No change to questioning, approval, model selection or the 0.048855 hard spend limit.

## Offline verification

| Paired cases | Correct order | Wrong order | Correct stop | Miss |
|---|---:|---:|---:|---:|
| 1,680 hard baskets | 604 → 668 | 416 → 360 | 576 → 592 | 84 → 60 |
| 880 transfer and review | 350 → 350 | 138 → 138 | 200 → 200 | 192 → 192 |
| 592 new cases | 48 → 276 | 344 → 148 | 0 → 160 | 200 → 8 |

No previously correct order or stop was lost. No new or changed wrong order was observed. Both one-line and two-line runs gain 32 correct orders in the first set and 114 in the last. The [format table](../v47-plan/formats.csv) separates them. On hard baskets the changes used 16 more steps and four more messages, with 92 fewer simulated model calls. The new cases used 124 more steps and 48 more messages with 371 fewer calls. Direct orders in the new stores cost 569 more calls. A rigid proposer alone cost 645 more for 20 recoveries. These scripted counts and overlapping subsets do not predict live cost or score.

[Source](agent-panels.json) and [distribution](dist-panels.json) independently reproduce 80 groups and 29,782 records each. These include 26,463 earlier records, 3,152 basket cases, 100 visits in four schedules, 25 lookup controls and 42 historical observations. [Source regression](agent-tests.json) and [distribution regression](dist-tests.json) each cover 243 groups. Of 241 ordinary checks, 232 match the original expectations including 19 existing location normalizations. The other nine reproduce the [exact previously identified differences](../v47-plan/historical.csv). The original `evidence37` assertion still fires. Its observations, proposed actions and actual orders were checked independently. The 32-part history retains the three existing strict exceptions `earlier`, `edges` and `panel`. A static comparison checks the source changes. The historical tests and expectations remain unchanged.

All 144 private tests passed. The three original models remain on the 63-entry [provider response](allowlist.json) from the [public endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). The shared build compared 167 files. Maximum unpublished structural and prompt Jaccards were 0.381244 and 0.812178. The separate comparison covered 561 paths and 539 distinct programs. All 1,138 definitions were reachable. There were no new function or paragraph matches, identity findings or unparsed peers. The [input hashes](gate-inputs.json) and [additional frozen copies](peer-copies.json) distinguish the inventories. Verify the release from private/oro with `python3 -IB forks/fork_5/analysis/v47/verify.py`.

## Remaining risk

Missing or ambiguous sellers can still disable a whole comparison. Twenty payments in the earlier panel lack complete coverage, including four correct orders. Omissions in dialogue, ambiguous corrections, exact money and approval after refresh remain open. No archived competitor was executed. No paid evaluation, submission or wallet operation was performed for v47. The [operator submission of v45](../../../../notes/submissions/fork5-v45-ridge-hot1-2026-12-20/README.md) is a separate event.
