# Paid simulation results for races 52–57

18 December 2026 · [Method and limitations](README-Codex.md) · [CSV](scores-Codex.csv) · [Full metrics](results-Codex.json)

Each agent ran the same 90 local tasks per race. The historical columns refer to the original competition. The original prompts and grader were unavailable, so these columns have different tests and cannot be subtracted to measure improvement.

| Race | fork_2 v40 | fork_4 v20 | fork_5 v5 | Highest historical raw score | Official winner and raw score |
|---|---:|---:|---:|---|---|
| [52](https://api.oroagents.com/v1/public/races/74bb7739-732e-455b-929c-954426956959) | 44/90 (48.89%) | 63/90 (70.00%) | 21/90 (23.33%) | [XING](https://api.oroagents.com/v1/public/agent-versions/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/problems?race_id=74bb7739-732e-455b-929c-954426956959) 39.45% | Curlew2 32.23% |
| [53](https://api.oroagents.com/v1/public/races/c11fd3e8-ab2b-449a-a482-0fd26e06a66a) | 49/90 (54.44%) | 67/90 (74.44%) | 22/90 (24.44%) | [Hero](https://api.oroagents.com/v1/public/agent-versions/06b1d486-c5b2-70e7-8000-2336ebb6c310/problems?race_id=c11fd3e8-ab2b-449a-a482-0fd26e06a66a) 24.45% | XING 23.33% |
| [54](https://api.oroagents.com/v1/public/races/f1c93341-45e5-4ba9-aa49-7db1afb1f416) | 46/90 (51.11%) | 59/90 (65.56%) | 21/90 (23.33%) | [Cheer-up](https://api.oroagents.com/v1/public/agent-versions/06b1e9af-c93e-7865-8000-332b7d27a429/problems?race_id=f1c93341-45e5-4ba9-aa49-7db1afb1f416), [Hero](https://api.oroagents.com/v1/public/agent-versions/06b1d486-c5b2-70e7-8000-2336ebb6c310/problems?race_id=f1c93341-45e5-4ba9-aa49-7db1afb1f416), [KISAME](https://api.oroagents.com/v1/public/agent-versions/06b2038d-20e4-7213-8000-c65d4075b81b/problems?race_id=f1c93341-45e5-4ba9-aa49-7db1afb1f416) 23.33% | XING 16.67% |
| [55](https://api.oroagents.com/v1/public/races/743d92b6-7b21-471a-83db-e42f9459ab1e) | 43/90 (47.78%) | 53/90 (58.89%) | 17/90 (18.89%) | [StaffOnly](https://api.oroagents.com/v1/public/agent-versions/06b20e50-05fb-7c79-8000-fa8c541a0bb9/problems?race_id=743d92b6-7b21-471a-83db-e42f9459ab1e) 32.22% | Hero 26.67% |
| [56](https://api.oroagents.com/v1/public/races/83fbbddd-0cb1-4db2-99e8-d311ca5b5351) | 49/90 (54.44%) | 63/90 (70.00%) | 26/90 (28.89%) | [Marklatte](https://api.oroagents.com/v1/public/agent-versions/06b22c03-a082-7fd5-8000-7c5c8fb2e232/problems?race_id=83fbbddd-0cb1-4db2-99e8-d311ca5b5351), [SPAIN](https://api.oroagents.com/v1/public/agent-versions/06b22343-0473-77e9-8000-e3b8e66d3dbd/problems?race_id=83fbbddd-0cb1-4db2-99e8-d311ca5b5351) 31.67% | MAGIC 27.78% |
| [57](https://api.oroagents.com/v1/public/races/76fe747a-0bfe-4a87-8728-af072d23d23b) | 45/90 (50.00%) | 55/90 (61.11%) | 22/90 (24.44%) | [Valorian](https://api.oroagents.com/v1/public/agent-versions/06b241b0-6fbf-7983-8000-2a55d03afb6d/problems?race_id=76fe747a-0bfe-4a87-8728-af072d23d23b) 15.56% | MAGIC 13.89% |
| Total | 276/540 (51.11%) | 360/540 (66.67%) | 129/540 (23.89%) | — | — |

## Contract wording and task conditions

All 18 initial runs are retained. The two terminal descriptions were varied after the pilot identified an early stop. Within each race 45 tasks use each wording. Different tasks populate the two groups. Each mode contributes 90 tasks across all six races.

| Condition | fork_2 v40 | fork_4 v20 | fork_5 v5 |
|---|---:|---:|---:|
| observed | 138/270 (51.11%) | 185/270 (68.52%) | 0/270 (0.00%) |
| plain | 138/270 (51.11%) | 175/270 (64.81%) | 129/270 (47.78%) |
| approve | 39/90 (43.33%) | 67/90 (74.44%) | 0/90 (0.00%) |
| ask | 15/90 (16.67%) | 63/90 (70.00%) | 27/90 (30.00%) |
| basket | 62/90 (68.89%) | 60/90 (66.67%) | 30/90 (33.33%) |
| basket_ask | 11/90 (12.22%) | 23/90 (25.56%) | 0/90 (0.00%) |
| decline | 79/90 (87.78%) | 80/90 (88.89%) | 40/90 (44.44%) |
| specified | 70/90 (77.78%) | 67/90 (74.44%) | 32/90 (35.56%) |

fork_5 v5 ended without a store action on 270 of the 270 tasks with the observed wording and 0 of the 270 with plain wording. The [offline role check](test_panel.py) holds the two inferred roles fixed. The frozen agent rejects both observed descriptions and accepts both short descriptions in that check.

## Execution and charges

| Agent | Correct orders | Correct declines | No shop action | Model calls | USD |
|---|---:|---:|---:|---:|---:|
| fork_2 v40 | 197 | 79 | 0 | 14,319 | 12.917355115 |
| fork_4 v20 | 280 | 80 | 0 | 8,453 | 8.661449870 |
| fork_5 v5 | 89 | 40 | 270 | 4,897 | 4.997568750 |

## Reasons for zero credit

One primary reason per episode in grading order. Missing approval and a missing required question are checked before the product match on submitted orders. A false decline means a qualifying basket was available within the simulated budget.

| Reason | fork_2 v40 | fork_4 v20 | fork_5 v5 |
|---|---:|---:|---:|
| approval missing | 1 | 0 | 0 |
| false decline | 196 | 72 | 104 |
| item or quantity | 66 | 108 | 37 |
| not cheapest | 1 | 0 | 0 |
| unfinished | 0 | 0 | 270 |

The one missing-approval result was fork_2 v40 on race 57 simulation `t-f7b4fecadf`. The shopper had approved the cart. The agent removed and restored one identical line before checkout. The simulator invalidates approval on every cart mutation and required a fresh yes. This is a local grading choice. No real purchase took place.


The 1,620 runs used 27,669 model requests. The combined charge was $26.576373735 within the $80 authorization. The ledger contains 0 requests without HTTP 200 and 0 without reported cost. The score includes every assignment. There were no second attempts at a task.

## Verification

The [offline audit](audit.py) reconciles the two billing logs with the episode charges, checks the agent hashes, and replays every recorded tool action against the frozen fixtures. The compact [evidence](evidence.json.xz) retains no provider key or model response text.
