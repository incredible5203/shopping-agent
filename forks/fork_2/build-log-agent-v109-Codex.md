# fork_2 v109 implementation and verification

22 December 2026 in Berlin · [Approved plan](update-plan-agent-v109-Codex-2026-12-22.md) · [Verification](analysis/v109-build/validation-Codex.json) · [Reproduction](analysis/v109-build/README.md)

The [constructor](analysis/v109-build/implement-Codex.py) checks numbered [v108](agent_v108.py), the decision at `f2198360e` and the selected trial. Reversing five local name changes in the reply handler recovers the original syntax tree. The names save 1,061 bytes. The functional changes consume 888 bytes. The result is 899,719 bytes, 173 fewer than v108, with 280 usable bytes left and SHA-256 `9c9662fb9664098a4d56ea7021f9850a24c296987307681279cd60b305b2aa2d`.

* [order_pattern](agent.py#L2091) uses the existing grounded quantity vocabulary and excludes the ambiguous alias “dozen”. An order for six units now receives the same protection as an order for 6.
* [note_reply](agent.py#L7917) recognizes the additional substitution and wait wording on a protected basket. It checks the speaker and the active conditional approval before retaining a withdrawal or a request to pay a final total.
* [reply_holds](agent.py#L10639) distinguishes those direct requests from reported speech, questions and objections. The changes confer no new tool, search or price-conversion capability.

## Paired observations

| Panel | v108 correct | v109 correct | Effect |
|---|---:|---:|---|
| Product and quantity | 4,088 / 4,576 | 4,328 / 4,576 | 160 prohibited payments and 80 visits with unauthorized edits removed. 176 missed restarts and 72 repeated refusals remain. |
| Wider quantities | 2,392 / 3,312 | 3,174 / 3,312 | 506 payments and 276 edit visits prevented across additional word and digit pairs. |
| Distinct price cases | 706 / 788 | 788 / 788 | 68 withdrawals and 14 final totals restored. All 96 earlier correct purchases retained. |
| Extended conversation | 4,401 / 8,597 | 4,545 / 8,597 | Forbidden operations decreased from 5,109 to 4,917. All 1,290 valid purchases retained. |
| Main shops | 34,624 / 34,640 | 34,624 / 34,640 | All 10,672 valid purchases intact. 16 premature cart changes persist. |
| Chronological decisions | 8,208 / 10,704 | 8,208 / 10,704 | 2,816 forbidden edits, 336 missed purchases, 24 unfinished visits, no forbidden charge in this panel. |

The [contract audit](analysis/v109-build/contracts-Codex.json) covers 844 raw price records before deduplication. On the distinct set seller calls fell from 6,808 to 6,790 and scripted requests from 12,180 to 11,804. Only 32 of 39,554 shop observations changed, all restored price outcomes in the original 256. The two speaker and scope screens each retain four missed purchases without a price limit. [Earlier product tests](analysis/v109-build/orchard-Codex.json) and [weaving](analysis/v109-build/weaving-Codex.json) also detect the quantity fix. These panels overlap.

The [separate approval audit](analysis/v109-build/contact-Codex.json) identified 24 differences in both historical runners. Correct visits rose from 86 to 102 out of 120. Six prohibited purchases and twelve missed purchases remain. Eight of the misses spend one extra scripted model request each, valued at $0.00038 per visit by the fixture. They make no extra seller call or buyer contact. This is a workload regression even though the fixture stays within its budget. The 16 restored orders use fewer requests.

Conversation calls fell from 64,606 to 64,366 and attempts from 75,025 to 74,941. [Median CPU time](analysis/v109-build/effort-Codex.json) across three orders rose from 10.02–10.26 to 10.31–10.36 ms. The [mixed panel](analysis/v109-build/mix-Codex.json) measured a paired median increase of 0.141 ms. The 1,097 mixed and 1,038 order checks each agreed across three schedules. Shared-machine timing does not establish production latency.

## Independent checks and limits

The [builder](analysis/v109-build/development-Codex.json) compared 167 sources. The [team check](analysis/v109-build/team-Codex.txt) covered 185 entries with worst result zero. All 49 current checks passed. Thirteen historical groups reconciled, including 470 trace locations, 71 earlier comparison files and the separately verified differences above. The archived replay retained 51 wins in 74 episodes with 1,392 recorded requests. The older checks remain partial at 3/4 approval proof, 1/4 interview, 5/7 purchase validation, 15/25 review scenarios and 38/42 v21 cases. The local simulator passed 19 tests and solved 23/23 tasks using loopback. These are local results. No paid evaluation, public qualification or submission took place.
