# fork_2 v108 implementation and verification

22 December 2026 in Berlin · [Approved plan](update-plan-agent-v108-Codex-2026-12-22.md) · [Reproduction](analysis/v108-build/README.md) · [Evidence](analysis/v108-build/validation-Codex.json)

## Scope and implementation

The input was [v107](agent_v107.py) at 899,912 bytes. The [constructor](analysis/v108-build/implement-Codex.py) verifies the plan commit `eee41afa6`, its evidence files and the numbered input. Renaming 131 local references from `instruction` to `phrase` recovered 655 bytes. Reversing the rename restored the original syntax tree. The five functional changes used 635 bytes. The resulting 899,892 bytes leave 107 usable bytes under the strict limit. SHA-256 is `7ff16dffb056134e03f58d4de6479f19367af1d9d9cf17dc0a677d41c18006a8`. The tree outside the three methods below is identical.

* [note_reply](agent_v108.py#L8080) retains the earlier limit when a buyer adds a condition to payment. A request to use or select another item and wait for permission preserves an existing fixed basket. A held final objection can trigger the existing payment refusal only in the tested one-contact workflow with no pending checkout or quote.
* [reply_holds](agent_v108.py#L10630) checks a leading negative instruction or payment question before testing the condition. A true comparison cannot turn that objection into consent.
* [cap_stop](agent_v108.py#L13151) recognizes the matching conditional grant for an already proven price refusal. It still checks the current approval context, the exact payable amount, the original scheduled limit, pending work and the available ending. No seller tool, model instruction, price conversion or search rule changed.

## Matched local results

| Group | v107 | v108 | Interpretation |
|---|---:|---:|---|
| Distinct price cases | 414 / 496 | 462 / 496 | 48 prohibited payments removed. All 96 valid purchases kept. 34 required purchases still missed. |
| Extended dialogue | 4,161 / 7,541 | 4,329 / 7,541 | 168 more fully correct visits. Prohibited edits decreased from 4,469 to 4,245. All 1,290 compliant purchases retained. |
| Main shops | 34,624 / 34,640 | 34,624 / 34,640 | All 10,672 valid purchases intact. 16 visits still contain an unauthorized edit. |
| Chronological decisions | 8,208 / 10,704 | 8,208 / 10,704 | 2,816 forbidden edits, 336 misses, 24 unfinished visits, no forbidden charge in this panel. 960 apparent successes conceal an earlier fault. |
| Original price shop | 216 / 256 | 224 / 256 | Eight changed visits out of the wider 39,554 shop observations. This group also contributes to the price panel. |

[Contract replay](analysis/v108-build/contracts-Codex.json) checked the original 256, added 216 and further 48 price cases before deduplication. The distinct set used 4,224 seller calls on each side. Scripted requests fell from 7,388 to 7,380. On the extended dialogue panel calls fell from 56,624 to 56,376 and proposals from 65,891 to 65,817. Each dialogue source agreed across three orders. [Measured median CPU time](analysis/v108-build/effort-Codex.json) ranged from 10.39 to 10.64 ms for v107 and 10.30 to 10.46 ms for v108. The [1,097 mixed visits](analysis/v108-build/mix-Codex.json) and [1,038 order checks](analysis/v108-build/authority-Codex.json) each agreed across three schedules. Paired CPU median difference on the mixed visits was +0.0345 ms. Shared machine timing does not predict production latency.

## Independent coverage

The [local builder](analysis/v108-build/development-Codex.json) compared 166 sources. The [team comparison](analysis/v108-build/team-Codex.txt) checked 184 entries with a worst result of zero. All 49 current checks passed. The history comparison reconciled 13 groups and checked 470 source locations, with the original outdoor change accounted for separately. The [71 archived comparison files](analysis/v108-build/observations-Codex.json) are checked against their references. The 74 recorded episodes retained 51 wins across 1,392 recorded requests. The older checks still report approval proof 3/4, interview 1/4, purchase validation 5/7, review scenarios 15/25 and v21 scenarios 38/42.

## Limits

The simulator needed loopback access. The successful run passed 19 tests and solved 23 of 23 scenarios. The independent checks used archived responses only. Recorded requests, scripted model proposals and distinct buyer visits have different denominators. Five historical checks remain partial. Retain the artifact for evaluation. Outstanding edits, missed payments and conflicting seller responses rule out a general safety claim. No new paid evaluation, public qualification or submission took place.
