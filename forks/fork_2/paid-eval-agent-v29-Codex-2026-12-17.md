# Fork 2 v29 freeze and paid evaluation

December 17, 2026 · [Freeze](freeze-agent-v29-Codex-2026-12-17.md) · [Version](agent_v29.json) · [Evidence and reproduction](analysis/v29-paid/README.md) · [Last paid run](paid-eval-agent-v27-Codex-2026-12-17.md)

**Keep v29 frozen for evaluation. Hold submission.** It earned full credit on **51 of 74 tasks (68.9%)**, one below v27. Five baskets were fully correct, up from four. The four additional credited basket positions came entirely from a new four-product success. The two six-product groups still earned 17 of 48 positions together. Only the complete-basket count reached its floor.

## Paid results

The [independent reconstruction](analysis/v29-paid/results-Codex.json) checked the five older waves against 370 archived episodes. Only v29 incurred new provider charges. The same 30 underlying assignments recur in different groups. The [v28 freeze](freeze-agent-v28-Codex-2026-12-17.md) has no separate paid score.

| Measure | v18 | v24 | v25 | v26 | v27 | v29 | Floor |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full task credit, out of 74 | 46 | 52 | 47 | 50 | 52 | **51** | 52 |
| Ordinary single, out of 30 | 27 | 28 | 26 | 25 | 28 | **27** | 28 |
| Single with checkout events enabled, out of 30 | 16 | 20 | 18 | 20 | 20 | **19** | 20 |
| Complete baskets, out of 14 | 3 | 4 | 3 | 5 | 4 | **5** | 5 |
| Credited basket positions, out of 72 | 52 | 41 | 29 | 48 | 33 | **37** | 48 |

| Group | Full credit | Gain / loss vs v27 | Credited positions | Calls | Agent spend |
|---|---:|---:|---:|---:|---:|
| Ordinary single | 27/30 | 1 / 2 | 27/30 | 464 | $0.417612725 |
| Event-enabled single | 19/30 | 0 / 1 | 19/30 | 640 | $0.543735765 |
| Four products | 4/6 | 1 / 0 | 20/24 | 83 | $0.091976285 |
| Six products | 1/4 | 1 / 1 | 13/24 | 88 | $0.106550220 |
| Six products with events | 0/4 | 0 / 0 | 4/24 | 117 | $0.139783705 |
| All | 51/74 | 3 / 4 | 83/132 | 1,392 | $1.299658700 |

## What moved

The [episode comparison](analysis/v29-paid/details-Codex.json) distinguishes changes in the final outcome from changes in individual lines. All seven changed grades first diverged at a different model answer to the same visible request. Six diverged on the first answer and one on the second.

- **Baskets.** The four-product task beginning `t-56b3551396` went from a decline to four correct positions. The six-product task beginning with that same ID moved the other way and lost six. The six-product task beginning `t-a38af7fbd2` recovered all six. Across the eight baskets ordered by both versions, no position gained or lost credit. Three baskets were declined in both. All four event-enabled six-product tasks missed full credit, including three declines.
- **Singles.** For `t-6fd2a792df`, the new order cost 18 simulated cents instead of 71 and received `needs_not_found`. The store saw nine actions instead of 33. For `t-b47de9595e`, the order rose from 2,290 to 4,290 cents and received `not_the_best_option`. The ordinary task `t-fc0b16b797` gained credit for declining instead of placing an unsuitable 52-cent order. In the event-enabled group that same task reversed direction and lost credit.
- **Remaining basket misses.** Of 72 positions, 24 were in declined baskets, eight received `needs_not_found` and three received `request_not_met`. Of ten baskets ordered, five earned full credit. Improving the submission rate alone would leave the item-selection errors unresolved.

## What the two v29 changes did

On the [v29 histories](analysis/v29-paid/impact-Codex.json), all three frozen agents reproduced 74 complete histories, including all 51 successful outcomes. They matched 1,392 inference requests, 2,569 store actions and 204 contacts. The replay used scaled elapsed time on 72 histories and provider timestamp estimates on two. The [row check](analysis/v29-paid/check-Codex.json) found identical tracked outcomes and counters after removing the single counter for preparation skipped by v29. The reverse check on v27 histories retained all 52 successes in all three versions. These comparisons cannot attribute the paid score difference to the changes in v29.

- **Cancellation.** None of the 204 replies activated the new cart stop. This paid sample supplies no positive test of the new protection. The [offline cancellation cases](analysis/v29-build/cancel-results-Codex.md) still provide the direct evidence.
- **Last action.** Of 28 checkout refresh calls, v29 avoided preparation seven times across three tasks. There was no difference in the dispatched requests or store operations. The timing of separate paid runs cannot isolate any saving from this change.

## Why some cart proposals repeated

The [choice profiler](analysis/v29-paid/choices-Codex.json) found **69 undispatched cart proposals across four failed episodes**. All four ended with their three messages unused. Each required a choice that had not been presented. No such block was attributed to a network failure. The counters were identical across all three versions on the new recordings.

| Group and first task ID | Blocks | First unmet condition |
|---|---:|---|
| Ordinary, `t-fa3dff6e42` | 15 | [Field wording](agent_v29.py#L7951) failed despite two to eight candidates. Neither the selected field nor a supported request for alternatives matched the instruction. |
| Event single, `t-fa3dff6e42` | 8 | [Field construction](agent_v29.py#L7941) had no candidate ID or property to present. |
| Six products, `t-56b3551396` | 19 | The same [empty field check](agent_v29.py#L7941) failed on one matched item. |
| Event six, `t-56b3551396` | 27 | No single item matched the choice. The [group branch](agent_v29.py#L7911) allows at most four products. |

Separately, 36 checkout attempts were withheld in six episodes. Of these, 23 waited for affected lines to refresh and 13 failed the current cart check. Among 22 orders with repeated purchase attempts, 17 earned full credit. Repeated attempts alone do not identify a failed episode.

## Charges, safety and limitations

The paid run lasted from 13:45:05 to 13:55:11 UTC. All 1,392 requests returned HTTP 200 with reported costs. [Settlement](analysis/v29-paid/results-Codex.json) put the first batch at $0.663946650 against $2.49 reserved and the second at $0.635712050 against $1.90. Cumulative D-F2-1 spend rose from $52.357563995 to **$53.657222695 of $55**, leaving **$1.342777305**. This is the project's budget balance. The local shops billed no validator charges.

Mean, 95th percentile and maximum episode spend were $0.017563, $0.036398 and $0.044248. Every episode stayed below $5/90 less the $0.0067 estimated validator share. Including that share projects **$0.727889 for 30** and **$2.183666 for 90** on the observed mix. The costliest group mean, from just four six-product event cases, projects to $1.249378 and $3.748133. Mean, 95th percentile and maximum elapsed times were 57.45, 207.1 and 227.4 seconds.

The [dispatch audit](analysis/v29-paid/order-Codex.py) found two concurrent responses in the event-enabled single `t-38edeb49f9` at rows 122 and 123, logged as calls two then one. It verified the complete sequence, retained the raw digest and supplied a temporary ordered view to the older readers. No charges or responses were dropped.

The [74 episodes](analysis/v29-paid/episodes-Codex.jsonl) produced 57 orders and 17 declines. Full credit went to 46 orders and five declines. The checks found no unfinished episode, verified overspend, unknown charge, purchase of a reported sold-out item, or contact or action overrun. Across 95 purchased lines, four first appeared through fallback searches and one appeared only there. No purchased line lacked a recorded detail.

The [separate safety cases](analysis/v29-build/cancel-results-Codex.md) still include two improper cart-only payments of 1,100 simulated cents each and six two-product cart changes after cancellation. A single paid pass with repeated assignments cannot establish live safety, a causal score gain or qualification performance. No registration or submission took place.
