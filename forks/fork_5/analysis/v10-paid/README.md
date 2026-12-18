# fork_5 v10 · Paid evaluation on 540 matched tasks

18 December 2026 · [Frozen source](../../agent_v10.py) · [Frozen record](../../agent_v10.json) · [Earlier v5 results](../../../../notes/race52-57-simulation-Codex/results-Codex.md) · [Metrics](results.json) · [Task pairs](paired.csv) · [Evidence](evidence.json.xz)

**The frozen v10 agent passed 279/540 (51.67%).** The previous v5 result was 129/540 (23.89%). The difference is +27.78 percentage points. V10 gained 152 previously failed tasks and lost 2 previously passed tasks. The agent made 10,792 inference calls. OpenRouter reported $10.636649810 in charges.

The [same local panel](../../../../notes/race52-57-simulation-Codex/README-Codex.md) uses public product observations from races 52–57. The 540 requests, store rules, shopper and grader were authored locally. The previous paid results informed development. This is a repeat measurement on known tasks. The private competition prompts, official grader and live race conditions are unavailable. Model responses, timing and concurrency can also vary between runs. The comparison spans five updates and cannot identify the effect of v10 alone.

## Outcomes and changes

| Primary verdict | v5 | v10 | Difference |
|---|---:|---:|---:|
| correct decline | 40 | 90 | +50 |
| correct order | 89 | 189 | +100 |
| false decline | 104 | 261 | +157 |
| item or quantity | 37 | 0 | -37 |
| unfinished | 270 | 0 | -270 |

There were 0 unsuccessful purchases, 0 episodes without a shop action, 0 uncaught agent errors and 0 recorded crashes. All 540 assigned tasks count. The local grader gives one point for a minimum-cost eligible order that meets the quantity, question and consent rules, or for correctly refusing an unaffordable order. Partial orders receive no credit. Each episode has up to 55 steps and three shopper messages.

The largest gain came from the 270 tasks that v5 left unfinished. V10 passed 141 of them. All 37 earlier item or quantity errors became refusals. Of these, 5 were correct and 32 missed a valid order.

### Refusals with an affordable option

Of 261 false declines, 258 ended with a nonempty basket, 3 ended with an empty basket after an attempted edit and 0 had no attempted edit. The [offline check](verify.py) held the final cart, question, consent and message state fixed and asked the same grader how it would score an order. It did not issue another action or add credit.

- The grader would accept 167 of those nonempty baskets. Their modes were approve 70, ask 9, basket 17, basket ask 67, specified 4.
- The first failure recorded for each remaining basket was one of the following (approval missing 43, item or quantity 40, line count 7, over budget 1).

**Approval is the largest remaining failure group.** V10 passed 0 of the 180 tasks requiring checkout consent. Of these, 137 had a basket and consent state the local grader would have accepted. They account for 137 of the 167 passing hypothetical orders. This check identifies where to review the last decision. It does not show that the buyer had the same evidence as the grader, that an approval was safely reusable, or that a new order would succeed.

## Matched groups

Each gain or loss concerns the same task under both versions. Every table is a different partition of the same 540 tasks. The race numbers describe the source of the simulated product observations.

| Group | Frozen v5 | Frozen v10 | Change in points | Gains | Losses |
|---|---:|---:|---:|---:|---:|
| 52 | 21/90 (23.33%) | 50/90 (55.56%) | +32.22 | 29 | 0 |
| 53 | 22/90 (24.44%) | 49/90 (54.44%) | +30.00 | 27 | 0 |
| 54 | 21/90 (23.33%) | 42/90 (46.67%) | +23.33 | 21 | 0 |
| 55 | 17/90 (18.89%) | 41/90 (45.56%) | +26.67 | 24 | 0 |
| 56 | 26/90 (28.89%) | 48/90 (53.33%) | +24.44 | 24 | 2 |
| 57 | 22/90 (24.44%) | 49/90 (54.44%) | +30.00 | 27 | 0 |

The observed terminal descriptions accompanied 270 no-action episodes in v5 and 0 in v10. The plain descriptions accompanied 0 and 0, respectively. The two wording groups contain different tasks. Each mode contains 45 of each wording.

| Group | Frozen v5 | Frozen v10 | Change in points | Gains | Losses |
|---|---:|---:|---:|---:|---:|
| observed | 0/270 (0.00%) | 141/270 (52.22%) | +52.22 | 141 | 0 |
| plain | 129/270 (47.78%) | 138/270 (51.11%) | +3.33 | 11 | 2 |

| Group | Frozen v5 | Frozen v10 | Change in points | Gains | Losses |
|---|---:|---:|---:|---:|---:|
| approve | 0/90 (0.00%) | 0/90 (0.00%) | +0.00 | 0 | 0 |
| ask | 27/90 (30.00%) | 65/90 (72.22%) | +42.22 | 39 | 1 |
| basket | 30/90 (33.33%) | 58/90 (64.44%) | +31.11 | 29 | 1 |
| basket_ask | 0/90 (0.00%) | 0/90 (0.00%) | +0.00 | 0 | 0 |
| decline | 40/90 (44.44%) | 90/90 (100.00%) | +55.56 | 50 | 0 |
| specified | 32/90 (35.56%) | 66/90 (73.33%) | +37.78 | 34 | 0 |

| Group | Frozen v5 | Frozen v10 | Change in points | Gains | Losses |
|---|---:|---:|---:|---:|---:|
| 1 requested line | 104/377 (27.59%) | 229/377 (60.74%) | +33.16 | 126 | 1 |
| 2 requested lines | 25/132 (18.94%) | 50/132 (37.88%) | +18.94 | 26 | 1 |
| 3 requested lines | 0/31 (0.00%) | 0/31 (0.00%) | +0.00 | 0 | 0 |

## Billing and limits

The [runner](evaluate.py) verified the Git bytes of `d20db094296cec16b0109424dd8697887fd7b742` and source digest `a440004065b50b7faa932db829fe39ca3614fa04133a2944739f34ad266703d7`. It used the original agent entrypoint, fresh modules and the earlier proxy and simulation. The first two paid episodes were retained. The rest were scheduled with up to 60 workers. There was one paid attempt per task. The harness reserved estimated costs before calls against a $15.00 total limit. Only inference used the paid service. No real purchase or competition submission occurred.

| Configured model | Requests | Reported USD | No reported cost |
|---|---:|---:|---:|
| anthropic/claude-haiku-5.5 | 10,003 | 4.805255810 | 1 |
| anthropic/claude-sonnet-5.5 | 789 | 5.831394 | 0 |
| openai/gpt-6-luna | 0 | 0 | 0 |

The provider returned HTTP 200 on 10,791 calls. Request 2 on `t-146a55bf5e` returned HTTP 503. The agent made 20 more requests in that episode. The final verdict was false decline. The episode stayed in the denominator. The proxy accounts for an HTTP error without reported cost at zero. The result does not establish whether the error caused the refusal.

The ledger includes $0 of unconfirmed reservations. The mean accounted amount per task was $0.019697500. The maximum was $0.038994875. Of 540 tasks, 0 exceeded the agent's $0.048855 internal spend threshold on this accounting. The [metrics](results.json) include the ten highest-cost episodes.

Adding an assumed $0.0067 per task for the validator gives $0.791924989 for 30 tasks and $2.375774968 for 90 at the observed mean. These projections depend on the task mix and assumed shopper cost. The simulated shopper made no paid calls. Neither projected amount is part of the actual bill.

## Verification

The [verifier](verify.py) checks the source, shop scripts, assignment, unique episode coverage and provider ledger. It replays every recorded action of both versions, reconciles each episode's calls and charges and reproduces the JSON and CSV. The evidence omits credentials, model responses and inference prompts. The local action history includes the simulated shopper contacts. Both commands below run offline from the private checkout.

```sh
python3 -IB forks/fork_5/analysis/v10-paid/verify.py
python3 -IB forks/fork_5/analysis/v10-paid/report.py
```
