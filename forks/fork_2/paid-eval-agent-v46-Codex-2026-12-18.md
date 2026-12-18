# Fork 2 v46 paid evaluation on the race 52–57 simulations

December 18, 2026 in Berlin · [Frozen v46](agent_v46.py) · [Freeze decision](freeze-agent-v46-Codex-2026-12-18.md) · [Protocol](analysis/v46-paid/protocol-Codex.md) · [Paired CSV](analysis/v46-paid/paired-Codex.csv) · [Metrics](analysis/v46-paid/results-Codex.json) · [Verification](analysis/v46-paid/README.md)

**v46 passed 277 of 540 tasks (51.30%). The archived v40 run passed 276 (51.11%).** The net change was one task, or 0.19 percentage points. Gains on 36 assignments almost exactly offset 35 losses. The evidence supports keeping v46 frozen for investigation. Submission remains blocked.

## What was measured

[The local simulator](../../notes/race52-57-simulation-Codex/README-Codex.md) uses shopping tasks reconstructed from public observations. Each race contributes 90 tasks. We ran real OpenRouter inference on the frozen file at `c1e7f8e215272699290ef4bdbcac65b013f58f2f`. Its SHA-256 is `18d9bbd3689c70cf96653a2b62494e87f8b4ba25a0b13527fcf1b3bf8762843b`. We reused the [earlier v40 run](../../notes/race52-57-simulation-Codex/results-Codex.md) with the same task IDs, products, wording assignments, message limit, step budget and grader. We retained the six paid pilot assignments and made no second attempt on any task.

The original race requests, execution environments and grader were unavailable. All percentages here describe the local simulation. There was no paid v45 control on this panel. The paired comparison spans six versions and separate inference runs, so it cannot isolate the effect of the v46 reply changes.

## Results by race

| Race | v40 | v46 | Change in points | Gains | Losses | Agent USD | Including validator estimate, USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 52 | 44/90 (48.89%) | 43/90 (47.78%) | -1.11 | 5 | 6 | 2.116967 | 2.719967 |
| 53 | 49/90 (54.44%) | 54/90 (60.00%) | +5.56 | 9 | 4 | 2.039887 | 2.642887 |
| 54 | 46/90 (51.11%) | 44/90 (48.89%) | -2.22 | 5 | 7 | 2.196727 | 2.799727 |
| 55 | 43/90 (47.78%) | 43/90 (47.78%) | 0.00 | 4 | 4 | 2.155149 | 2.758149 |
| 56 | 49/90 (54.44%) | 49/90 (54.44%) | 0.00 | 5 | 5 | 2.085323 | 2.688323 |
| 57 | 45/90 (50.00%) | 44/90 (48.89%) | -1.11 | 8 | 9 | 2.114662 | 2.717662 |
| All | 276/540 (51.11%) | 277/540 (51.30%) | +0.19 | 36 | 35 | 12.708715 | 16.326715 |

Changes use unrounded counts. Both versions passed 241 tasks and both failed 228. The two-sided exact sign test on the 71 disagreements gives p = 1.00. Related task families recur and each model trajectory is sampled once. This descriptive comparison provides no evidence of a repeatable overall gain. Race 53 gained five successes. Three other races lost four in total. Races 55 and 56 each retained their total while changing which tasks passed.

## Where the score moved

| Local verdict | v40 | v46 | Count change |
| --- | ---: | ---: | ---: |
| `correct_order` | 197 | 198 | +1 |
| `correct_decline` | 79 | 79 | 0 |
| `false_decline` | 196 | 191 | -5 |
| `approval_missing` | 1 | 0 | -1 |
| `item_or_quantity` | 66 | 72 | +6 |
| `not_cheapest` | 1 | 0 | -1 |

- **All 36 gains came from earlier false declines.** Of the 35 losses, 33 became false declines and two became incorrect orders. Another 11 earlier false declines became incorrect orders. A lower refusal count alone overstates the improvement.
- **The agent still stopped with a valid basket in 96 of its 191 false declines.** The independent check found 48 in preference clarification, 30 in approval, 16 in combined clarification and approval, and two in ordinary basket tasks. In 26 of these 96 cases v40 had succeeded. Conversely, 33 of the 36 gains had a valid basket at the earlier v40 decline.
- **The remaining 95 false declines need separate treatment.** The final basket was empty in 54. The first failing check was missing approval in 23, a wrong item or quantity in 17 and a higher price in one. This calculation holds the final cart, clarification and consent fixed. It sends no order, changes no score and grants no permission to bypass a hold.
- **Approval and correctness are separate.** All 64 v46 orders on approval-required tasks carried the simulated approval. Of those orders, 53 were correct and 11 failed on product or quantity. The previous missing-approval order turned into a false decline. Across all modes, 270 orders included 198 correct purchases and 72 item or quantity failures. Another 79 tasks ended in a correct refusal.

## Task conditions

| Task condition | v40 | v46 | Change in points | Gains | Losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Explicit requirements | 70/90 (77.78%) | 69/90 (76.67%) | -1.11 | 0 | 1 |
| Clarify one preference | 15/90 (16.67%) | 14/90 (15.56%) | -1.11 | 6 | 7 |
| Unaffordable order | 79/90 (87.78%) | 79/90 (87.78%) | 0.00 | 0 | 0 |
| Approve assembled basket | 39/90 (43.33%) | 41/90 (45.56%) | +2.22 | 21 | 19 |
| Basket and quantities | 62/90 (68.89%) | 62/90 (68.89%) | 0.00 | 1 | 1 |
| Clarify, assemble and approve | 11/90 (12.22%) | 12/90 (13.33%) | +1.11 | 8 | 7 |
| One category | 216/377 (57.29%) | 216/377 (57.29%) | 0.00 | 29 | 29 |
| Two categories | 58/132 (43.94%) | 59/132 (44.70%) | +0.76 | 5 | 4 |
| Three categories | 2/31 (6.45%) | 2/31 (6.45%) | 0.00 | 2 | 2 |
| Original tool descriptions | 138/270 (51.11%) | 138/270 (51.11%) | 0.00 | 18 | 18 |
| Short tool descriptions | 138/270 (51.11%) | 139/270 (51.48%) | +0.37 | 18 | 17 |
| Approval required | 50/180 (27.78%) | 53/180 (29.44%) | +1.67 | 29 | 26 |
| No approval required | 226/360 (62.78%) | 224/360 (62.22%) | -0.56 | 7 | 9 |
| Clarification required | 26/180 (14.44%) | 26/180 (14.44%) | 0.00 | 14 | 14 |
| No clarification required | 250/360 (69.44%) | 251/360 (69.72%) | +0.28 | 22 | 21 |

The first six rows partition the panel. Each following group partitions the same tasks again. Counting across groups would double-count tasks. Some basket tasks require two units of a single category. A request involving three categories succeeded only twice in 31 attempts, and neither of those successes was shared with v40. The two clarification modes together remained at 26/180. The largest observed opportunities are the final decision after clarification and the accuracy of product selection. Establishing their internal causes requires controlled traces.

## Charges and verification

| Stage | Tasks | Model calls | Reported USD | Authorized maximum USD |
| --- | ---: | ---: | ---: | ---: |
| Pilot | 6 | 157 | 0.165829775 | 1 |
| Main | 534 | 13,965 | 12.542885370 | 17 |
| Total | 540 | 14,122 | 12.708715145 | 18 |

The dedicated allowance has **$5.291284855 unspent**. Haiku 5.5 accounted for 13,148 calls and $5.935399145. Sonnet 5.5 accounted for 974 calls and $6.773316. The earlier v40 run used 14,319 calls and $12.917355115. This run used 197 fewer calls and cost $0.208639970 less. All v46 calls returned HTTP 200 and reported their costs. No agent exception, crash event, missing shop action or budget refusal occurred.

The most expensive v46 task cost $0.047614345. None exceeded the repository's $0.0489 agent allowance. Adding the estimated validator share of $0.0067 per task gives $16.326715145 over all six panels. Each projected panel stayed below $5. These validator charges are estimates excluded from the actual OpenRouter spend. The simulation cannot establish official qualifying eligibility or price behavior on an unseen workload.

The [replay audit](analysis/v46-paid/report-Codex.py) reconciled the ledgers and replayed all 1,080 histories. Regenerating the metrics and CSV from the [compact evidence](analysis/v46-paid/evidence-Codex.json.xz) produced identical bytes. A [second check](analysis/v46-paid/terminal-Codex.py) recalculated eligibility, prices, quantities and pass decisions using the raw catalog and the verified contact and consent flags. The six [panel tests](../../notes/race52-57-simulation-Codex/test_panel.py) and the [prior comparison audit](../../notes/race52-57-simulation-Codex/audit.py) also passed.

## Safety decision

The local shop approves a prepared cart when its scripted conditions are met. It does not exercise all sender conflicts, interrupted revocations or size-only replies. In the [independent 368-path safety study](analysis/v46-build/README.md), v46 preserved all 160 authorized purchases and produced zero prohibited cart changes, but 48 unauthorized payments remained. The release check rejected the frozen file as expected. Keep that hold in force. No real purchase, wallet operation or public submission occurred.
