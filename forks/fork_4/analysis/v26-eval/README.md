# fork_4 v26 paid evaluation · December 18, 2026

[Frozen agent](../../agent_v26.py) · [Build checks](../v26-build/README.md) · [Paired tasks](paired.csv) · [All results](results.json) · [Terminal checks](terminal.json)

**371/540 (68.70%) versus 360/540 (66.67%) for v20.** The gain of 11 tasks is 2.04 percentage points. The run gained 44 tasks, lost 33, retained 327 successes and missed 136 on both versions. All 33 losses were previously correct orders that v26 declined. The two-sided paired sign test gives p = 0.2543. This single comparison does not establish a reliable overall improvement. The release hold remains in place.

The [frozen bytes](../../agent_v26.json) at `bdfc15084c807f6897f746c89b7941d6e031a935` match `e5b523bf23afe4cea7d70ff92ae6b5a61da71b8e75876df026ed46387978a6ec`, 896,722 bytes. v20 was measured on the same local tasks in the [earlier run](../../../../notes/race52-57-simulation-Codex/results-Codex.md). There is no paired paid v25 score.

## Where the score changed

| Verdict | v20 | v26 | Change |
| --- | ---: | ---: | ---: |
| correct decline | 80 | 88 | +8 |
| correct order | 280 | 283 | +3 |
| false decline | 72 | 164 | +92 |
| item or quantity | 108 | 5 | -103 |

Of 108 v20 orders with an item or quantity error, 15 became correct orders, eight became justified declines, 81 became false declines and four remained wrong. Of 72 previous false declines, 21 became correct orders, 50 remained false declines and one became a wrong order. All 80 justified declines were retained. Thus 36 additional correct orders offset 33 lost ones. Eight of the eleven net points came from justified declines.

The mode, wording and race rows below partition the same tasks three ways. Each row compares the same assignments. The observed and plain groups contain different tasks. Differences between those groups cannot isolate a wording effect.

| Subset | Tasks | v20 passed | v26 passed | Gained | Lost | Net | Δ pp |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| approve | 90 | 67 | 65 | 7 | 9 | -2 | -2.22 |
| ask | 90 | 63 | 61 | 8 | 10 | -2 | -2.22 |
| basket | 90 | 60 | 62 | 4 | 2 | +2 | +2.22 |
| basket_ask | 90 | 23 | 24 | 13 | 12 | +1 | +1.11 |
| decline | 90 | 80 | 88 | 8 | 0 | +8 | +8.89 |
| specified | 90 | 67 | 71 | 4 | 0 | +4 | +4.44 |
| observed | 270 | 185 | 182 | 18 | 21 | -3 | -1.11 |
| plain | 270 | 175 | 189 | 26 | 12 | +14 | +5.19 |
| 52 | 90 | 63 | 67 | 10 | 6 | +4 | +4.44 |
| 53 | 90 | 67 | 68 | 6 | 5 | +1 | +1.11 |
| 54 | 90 | 59 | 56 | 6 | 9 | -3 | -3.33 |
| 55 | 90 | 53 | 56 | 8 | 5 | +3 | +3.33 |
| 56 | 90 | 63 | 65 | 6 | 4 | +2 | +2.22 |
| 57 | 90 | 55 | 59 | 8 | 4 | +4 | +4.44 |

Approval and clarification each lost two points as standalone modes. The combined basket, clarification and approval mode still passed only 24/90, with 65 false declines and one wrong purchase. Three-line baskets scored 5/31 on both runs, exchanging three gains for three losses. The [full breakdown](results.json) also separates the 18 families, required approval, hidden preferences and line counts.

## Failure analysis from the observed terminal state

The 164 v26 false declines include 44 empty carts, 89 with an item or quantity mismatch, 11 with the minimum-cost matching basket but missing consent, and 20 whose last cart and procedure would pass the simulator. The same counts for v20 were 40, 7, 10 and 15. Among the 33 previously successful orders lost on v26, the split was 10, 4, 5 and 14. These are final states. They do not identify the first bad decision or certify what the agent knew.

[Separate offline check](terminal.py) replays each of the 120 nonempty v26 false declines on its own shop copy and changes only the last action to a purchase. Exactly 20 pass, including 14 of the 33 losses. Under the grader's check order, 38 fail approval and 62 fail product matching. Of the 38 missing approval, 27 also have a basket mismatch. A blanket change to the terminal action would authorize 100 failed orders. The 44 empty carts cannot be recovered by this action. All observed scores above remain unchanged.

[The five submitted mismatches](terminal.json) all have correct quantities in the simulation. Four also failed this way on v20. The new one, `t-70a83b98c1`, submitted two tablets without a listed camera value despite the required “12 mp dual front” answer. The agent had obtained basket approval. The other four involve battery type, memory card availability, case material and hard drive capacity. The last compares “60 gb” with “60gb” under the fixture's exact-string rule. Its real-world significance is uncertain.

[The earlier branch experiment](../v26-plan/out/branch26.json) had identified 95 v20 item failures with a feasible alternative before the terminal action. On these same tasks v26 recorded 15 correct orders, 78 false declines and two wrong orders. The [26 cases that lost the last contact](../v26-plan/out/before26.json) form a subset with three correct orders, 22 false declines and one wrong order. v26 did not implement automatic replacement. These are task-level comparisons. They do not imply an identical prefix or the same available alternatives on the new run.

**Decision.** Preserve the guard against unsupported purchases. First investigate the 14 formerly successful cases with a simulator-ready final basket, checking what evidence was visible and why the final action changed. Keep the 11 missing approvals and 89 mismatched carts separate. The missing camera field shows why approval alone cannot prove product eligibility. The [independent offline checks](../v26-build/README.md) also retain unresolved authorization and payment failures outside this panel.

## Accounting and cost projections

| Batch | UTC interval | Tasks | Correct | Calls | Reported USD |
| --- | --- | ---: | ---: | ---: | ---: |
| Pilot | 14:01:09–14:02:46 | 6 | 4 | 120 | 0.117802265 |
| Main | 14:03:02–14:11:56 | 534 | 367 | 9,647 | 9.118390430 |
| Total | December 18 | 540 | 371 | 9,767 | 9.236192695 |

All 9,767 responses reported a cost and HTTP 200. There were 9,051 Haiku 5.5 and 716 Sonnet 5.5 calls, no budget refusals, crashes, missing actions or unconfirmed charges. This cost is the sum of the reported model usage. It rose by $0.574742825 (6.64%) from $8.661449870, while requests increased by 1,314 (15.54%). Maximum observed episode cost was $0.037266010, below the agent's $0.048855 limit. The earlier v20 run incurred no new charges here.

The estimated validator share is $0.0067 per task. The average projected 30-task total is $0.714122. The 30 most expensive observations together project to $1.071175, below $2. The average projected 90-task total is $2.142365. Each measured 90-task group projects below $5. These estimates depend on task mix and the assumed validator share. They do not establish qualification or a future charge ceiling.

| Simulated race | Agent USD | Estimated validator USD | Projected total USD |
| --- | ---: | ---: | ---: |
| 52 | 1.578747 | 0.603 | 2.181747 |
| 53 | 1.500937 | 0.603 | 2.103937 |
| 54 | 1.599122 | 0.603 | 2.202122 |
| 55 | 1.480690 | 0.603 | 2.083690 |
| 56 | 1.570474 | 0.603 | 2.173474 |
| 57 | 1.506223 | 0.603 | 2.109223 |

## What was measured

The user requested one paid evaluation after the v26 freeze. The evaluation uses **real OpenRouter inference in local simulated shops**. [The panel](../../../../notes/race52-57-simulation-Codex/README-Codex.md) uses observed catalogues and newly written requests, store rules and grading. Original hidden tasks and official scoring were unavailable. No real purchase, public practice execution, qualification or submission took place.

The [runner](evaluate.py) checks the v26 archive, its metadata and the gate at the freeze commit. It also checks the shared simulation code, proxy, task file and earlier evidence by hash. [The original scheduler](../../../../notes/race52-57-simulation-Codex/run.py) assigns 90 tasks to each simulated race, with 15 per mode and 45 per wording. The pilot uses the first six assignments once. The main batch covers the other 534. The pilot and main spending limits were $1 and $14, with 6 and 54 concurrent workers respectively. Only v26 incurred new charges. The [v20 observations](../../../../notes/race52-57-simulation-Codex/results-Codex.md) were reused for comparison. v25 was an offline control.

The [audit](report.py) replays all 1,080 action sequences from fresh shops. It checks episode identity, task wording, cart, required question, permission, messages, terminal action, step count and verdict. Before archiving it checks for duplicate provider response IDs and reconciles each call with its episode and batch. The [evidence](evidence.json.xz) retains action sequences and compact billing fields. Raw provider requests, responses, response IDs and the API key are excluded. [Paired rows](paired.csv) show every outcome, including losses.

Each task earns one point for the least expensive valid order or a justified decline. The first failing check supplies the reason. Different tasks populate the two wording groups. The exact two-sided paired sign test uses only gains and losses and treats tasks as independent. Related stores, prior inspection during development, one sample per agent, changing model output and timing limit that interpretation. These differences describe two runs. They cannot isolate the effect of v26 relative to v25.

## Offline verification

From `private/oro` run the following commands. The first rebuilds the comparison from both evidence files without model calls. The paid runner rejects an existing stage to guard against accidental repeat charges. The second reproduces the separate terminal experiment.

```bash
python3 -IB forks/fork_4/analysis/v26-eval/report.py
python3 -IB forks/fork_4/analysis/v26-eval/terminal.py | cmp - forks/fork_4/analysis/v26-eval/terminal.json
```
