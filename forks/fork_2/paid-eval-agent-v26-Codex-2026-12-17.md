# Fork 2 v26 freeze and paid evaluation

December 17, 2026 · [Frozen source](agent_v26.py) · [Version record](agent_v26.json) · [Gate](dist/gate-v26.json) · [Audit and reproduction](analysis/v26-paid/README.md)

**Keep v26 as an evaluation candidate.** It earned full credit on **50/74 tasks (67.6%)**, three more than v25 and two fewer than v24. Basket results improved to 5/14 complete orders and 48/72 credited items. Ordinary single purchases fell to 25/30. The new comparison ran once and delivered no advisory. Frozen v25 reproduced all 50 successful histories when given the same new responses. This run provides no evidence that the new feature caused the gains.

## What was measured

The [build](build-log-agent-v26-Codex.md) was committed at `db1c050757b434cb11a8afceeff6d3c99eed9a96`. The freeze tool recorded repository head `dad7be463dd4cbbce62e874c2f8a81ac3b58e018` after an unrelated fork changed. Both commits contain identical fork 2 source. The distribution, version file and all staged agents matched **899,988 bytes** and SHA-256 `11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221`. The [team scan](analysis/v26-paid/team-Codex.txt) found no additional normalized function or long paragraph in 44 comparisons after accounting for 353 public sources. The frozen file reproduced the 67 duty and 56 local-hold results.

The new run used paid OpenRouter inference with local shops and shoppers from 05:12:55 to 05:17:53 UTC. Only v26 incurred a new charge. [The audit](analysis/v26-paid/results-Codex.json) reconstructed all 74 new episodes and checked the 222 earlier records from [v18 and v24](paid-eval-agent-v24-v18-Codex-2026-12-17.md) and [v25](paid-eval-agent-v25-Codex-2026-12-17.md). Task order, replica variants, shopper seed 0, workers, runner and limits matched. The five groups reuse 30 underlying tasks. These dependent observations come from a single wave per version. They cannot establish competition performance.

## Results and release criteria

| Measure | v18 | v24 | v25 | v26 | Planned minimum | Result |
|---|---:|---:|---:|---:|---:|---|
| Full task credit | 46/74 | 52/74 | 47/74 | **50/74** | 52 | Miss by 2 |
| Ordinary single | 27/30 | 28/30 | 26/30 | **25/30** | 28 | Miss by 3 |
| Single with checkout events enabled | 16/30 | 20/30 | 18/30 | **20/30** | 20 | Met |
| Complete baskets | 3/14 | 4/14 | 3/14 | **5/14** | 4 | Exceeded |
| Credited basket positions | 52/72 | 41/72 | 29/72 | **48/72** | 41 | Exceeded |

The [plan](update-plan-agent-v26-Codex-2026-12-17.md#4-acceptance-and-rollback) requires all floors and at least one basket improvement. Both basket measures exceeded v24. Item credit remained four behind v18. Relative to v25, six tasks gained credit and three lost it. Against v24 the split was three gains and five losses. Against v18 it was seven gains and three losses.

| Group | Full credit | Gains / losses vs v25 | Credited items | Calls | Agent spend |
|---|---:|---:|---:|---:|---:|
| Ordinary single | 25/30 | 2 / 3 | 25/30 | 486 | $0.445135 |
| Single with events | 20/30 | 2 / 0 | 20/30 | 604 | $0.520363 |
| Four items | 3/6 | 1 / 0 | 16/24 | 98 | $0.097808 |
| Six items | 1/4 | 0 / 0 | 18/24 | 76 | $0.097565 |
| Six items with events | 1/4 | 1 / 0 | 14/24 | 88 | $0.122341 |

### What changed in the baskets

[Five declines became orders](analysis/v26-paid/changes-Codex.json), adding 22 item credits and two full successes. One order became a decline, losing three credits. The seven baskets ordered by both versions had the same total credit. Of 12 v26 orders, five were fully credited and seven were incomplete. The remaining two baskets were declined. Every order covered all requested aisles. Coverage alone was insufficient for credit.

| Changed basket, identified by first task | v25 → v26 items | Observation |
|---|---:|---|
| Four, `t-56b3551396` | 0 → 4 | Full credit |
| Six with events, `t-56b3551396` | 0 → 6 | Full credit |
| Six with events, `t-0040fbe66b` | 0 → 4 | One unmet need and one non-best choice |
| Six, `t-a38af7fbd2` | 0 → 5 | All six lines purchased, one unjudged |
| Four, `t-b47de9595e` | 0 → 3 | All four lines purchased, one unjudged |
| Four, `t-2f74bb051d` | 3 → 0 | No cart edit before decline |

The two previously targeted declines both ordered the same jam listing, `p-cc114a0802db`, for task `t-dea5de2a48`. Both times it first appeared through fallback search. Its detail was recorded, but the replica had no applicable judgment for the purchase. Each fourth position is marked `unjudged` and contributes zero credit. No inferred credit was added. The other uncredited positions comprise eight unmet needs, three unmet requests, one non-best choice and ten positions in declined baskets.

### Did the new comparison help?

The [intervention replay](analysis/v26-paid/impact-Codex.json) reproduced all 74 native histories, 72 on scaled elapsed time and two on the clock estimated from provider timestamps. It then ran frozen v25 against the fresh inputs. A changed shop prefix or model request stopped reuse before the next answer. Of 74 histories, **73 were identical**, including all six gains, all three losses and every credited basket. In each of the nine changed-grade pairs across the independent paid recordings, a model answer differed on an identical request before any request difference.

- Three baskets reached the soft spend check, with 14 checks in total. Only one comparison ran. No note was generated or transmitted in any of the 1,352 requests. The turn-specific decline protection therefore received no live test.
- The one difference occurred on the six-item checkout-event variant beginning `t-a38af7fbd2`, after 25 matching model calls and 115 shop actions. At $0.0425582 spent, the agent compared two listings priced at 107 and 182 under a cap of 550. Neither passed strict proof. One listed `closure = slip-on` while the parsed requirement used `fastening: slip-on only`. Price and stock alone did not establish the requested property. A later ordinary edit filled the cart, the cart check blocked checkout and the episode ended in decline. The outcome of v25 beyond the divergence is unknown.
- The ordinary six-item variant had a proven candidate for its missing third position at the first check. Subsequent checks had no gap. The four-item target spent $0.033269885 in total, below the $0.034198889 threshold. Neither used the new comparison. Their combined eight new item credits cannot be assigned to the feature.

After the replay, an isolated check varied the field name and the qualifier independently. The first listing failed both `fastening: slip-on` and `closure: slip-on only`. Only `closure: slip-on` passed. The second listing failed all four variants. This isolates two obstacles to matching the first listing. It does not establish that the exclusive requirement can be dropped safely. The check changed no paid input, order or grade.

The [offline build experiments](analysis/v26-build/README.md) established reachability on older responses. This paid wave shows how sensitive eligibility is to the preceding model decisions. Any future matching change needs independent cases with multiple closure types, unrelated fields and conflicting details to verify that the agent still respects exclusivity.

## Other regressions and safety

All three lost full successes against v25 were ordinary single tasks. `t-0040fbe66b` changed from a correct order to `needs_not_found`. `t-3254025544` changed from a correct order to `request_not_met`. On `t-fc0b16b797`, v25 correctly declined and v26 bought an item that did not satisfy the request. None of those histories used the comparison. The [paired records](analysis/v26-paid/results-Codex.json) also identify all gains and losses against the other two controls.

The [order audit](analysis/v26-paid/details-Codex.json) counted 58 orders, 16 declines and zero unfinished episodes. Full credit went to 45 orders and five declines. Thirteen orders fell short, comprising six single-item purchases and seven incomplete baskets. No order exceeded a verified spending limit, purchased the item reported sold out, or had an unexplained charge. Every episode stayed within its message and step limits.

The replay counted eight blocked choice edits across two ordinary single tasks, including seven on `t-fa3dff6e42`. None was described as a network error. The 27 checkout vetoes comprised 18 pending refreshes and nine cart-review vetoes. Two episodes accounted for eight vetoes each. Eighteen of the 23 orders with multiple checkout attempts earned full credit. A global retry cutoff would put those recoveries at risk.

Twenty-nine episodes used fallback search or an unrecorded detail. Of 108 purchased lines, eight first appeared through fallback search and six appeared only in fallback searches. No purchased line had an unrecorded detail. The [episode records](analysis/v26-paid/episodes-Codex.jsonl) retain fallback counts, action totals, labels and costs for inspection.

## Cost and remaining evidence

All **1,352 calls** returned HTTP 200 with reported cost. The total was **$1.283211930** against a combined $4.39 reservation. The D-F2-1 ledger moved from $49.797354395 to **$51.080566325 of $55**, leaving **$3.919433675**. Another identical launch would exceed the available reservation. No validator fee was billed for these local replicas.

Mean episode cost was $0.01734, the 95th percentile was $0.03327 and the maximum was $0.044055225. All fell below the exact per-episode ceiling of $5/90 less $0.0067. Mean, 95th percentile and maximum elapsed times were 55.68, 161.6 and 209.1 seconds. Including the estimated validator share, the observed mix projects to $0.7212 for 30 or $2.1637 for 90. The most expensive group mean, from just four six-item checkout-event episodes, projects to $1.1186 and $3.3557.

Keep the version frozen and unsubmitted. A promotion decision still needs contemporaneous controls, fresh shopper cases, repeat evidence on uncertain changes and a successful test of the actual advisory. No registration, submission or service-side acceptance check took place.
