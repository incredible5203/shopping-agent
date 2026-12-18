# Fork 2 v40 development build

December 18, 2026 in Berlin · [Approved plan](update-plan-agent-v40-Codex-2026-12-18.md) · [Verification](analysis/v40-build/README.md) · [Official build](analysis/v40-build/build-Codex.json) · [Audit](analysis/v40-build/audit-Codex.json)

**U41 is for evaluation.** The fallback remains [v39](agent_v39.py) frozen in `274f7a230`. Unauthorized purchases and cart edits still block submission. There was no paid evaluation or submission.

## Implementation

The [selected combination](analysis/v40-plan/refined-Codex.json) from `ff51549f5`, working source and distribution are identical. The artifact has 898,449 bytes and SHA-256 `4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc`. This saves 65 bytes and leaves 1,550 usable bytes under the strict limit.

| Stage | Bytes | Behavioral boundary |
| --- | ---: | --- |
| Layout | 894,081 | Remove 4,433 horizontal spaces following commas or colons on 3,210 lines outside formatted strings. Require exact reversal, token and syntax equality and 2,095 identical executable blocks. |
| R | 898,285 | [Recognize the joint restriction](agent.py#L2500), [resolve each authorized action and its price condition](agent.py#L8769), and [accept a joint instruction accompanying a verified choice](agent.py#L8030) only for the same turn and displayed value. |
| Q | 898,317 | [Keep the current hold or stop](agent.py#L8764) when the buyer confirms one of five additional packaging materials. |
| E | 898,400 | [Keep the prior stop](agent.py#L8765) during a direct request for more time after an event and cancellation. |
| V | 898,449 | [Withhold payment](agent.py#L8766) on a direct personal payment instruction after a recorded selection. Leave authorized preparation available. |

Only `Request.read_budget`, `Interview.note_reply` and `Interview.offer_choices` changed behavior. The two new pieces of episode state are `basket_clause` for the combined restriction and `basket_choice` for a pending choice with a matching turn and value. The latter is consumed only in the fresh, verified single-hit branch. A grant for held goods continues to use `approval_context`. No change was made to checkout arithmetic, spending limits, the dispatch or recovery functions, the model configuration or store interfaces. All 1,282 signatures agree.

## Verification

The [local builder](analysis/v40-build/build-Codex.json) passed all 44 comparisons, with worst unpublished structural and prompt similarities of 0.320376 and 0.775717. It found no security, identity or explanatory-text issues. The independent team comparison found no non-public overlap. The original 49 checks and 672 recovery paths retained 156 orders, with no invalid or unfinished result.

The [additional study](analysis/v40-build/additional-Codex.json) improved from 498 to 712 of 756 paths. Correct purchases rose from 346 to 354. Unapproved charges fell from 218 to 22 and prohibited edits from 92 to seven. All 128 joint permission paths passed. There was no new error type or lost clean trace in the 32 individual additions. The 1,300 contacts were unchanged. Store calls decreased by 181. Simulated model calls increased by 132, including 48 on twelve incomplete optional paths that now avoid buying the wrong alternative.

The [verification record](analysis/v40-build/README.md) covers the 44 reproduced reports, additional store outcomes, the initially divergent observer check and its independent reruns. The remaining 44 failures include unauthorized actions, unresolved ownership and incomplete edit-only instructions. This build cannot be submitted.
