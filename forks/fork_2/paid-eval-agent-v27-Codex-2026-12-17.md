# Fork 2 v27 freeze and paid evaluation

December 17, 2026 · [Frozen source](agent_v27.py) · [Gate](dist/gate-v27.json) · [Evidence and reproduction](analysis/v27-paid/README.md) · [Acceptance criteria](update-plan-agent-v27-followup-Codex-2026-12-17.md#acceptance-and-unresolved-decisions)

**Keep v27 frozen for evaluation. Do not promote it.** It earned full credit on **52/74 tasks (70.3%)**, two above v26. Ordinary single purchases gained three wins. Complete baskets fell from five to four and item credit fell by 15. Both basket floors failed. Frozen v26 reproduced all 74 new histories on the same recorded inputs. The measured differences between the paid runs cannot be attributed to the v27 changes.

## Results against the registered floors

| Measure | v18 | v24 | v25 | v26 | v27 | Minimum | Decision |
|---|---:|---:|---:|---:|---:|---:|---|
| Full task credit | 46/74 | 52/74 | 47/74 | 50/74 | **52/74** | 52 | Met |
| Ordinary single | 27/30 | 28/30 | 26/30 | 25/30 | **28/30** | 28 | Met |
| Single with checkout events enabled | 16/30 | 20/30 | 18/30 | 20/30 | **20/30** | 20 | Met |
| Complete baskets | 3/14 | 4/14 | 3/14 | 5/14 | **4/14** | 5 | Miss by 1 |
| Credited basket positions | 52/72 | 41/72 | 29/72 | 48/72 | **33/72** | 48 | Miss by 15 |

Basket item credit trailed v18 by 19 positions. Across all tasks v27 gained four wins and lost two against v26. Against the older recordings it gained six and lost one versus v25, gained three and lost three versus v24, and gained seven and lost one versus v18.

| Group | Full credit | Gains / losses vs v26 | Item credit | Calls | Agent spend |
|---|---:|---:|---:|---:|---:|
| Ordinary single | 28/30 | 3 / 0 | 28/30 | 455 | $0.413922675 |
| Single with events | 20/30 | 0 / 0 | 20/30 | 624 | $0.516019915 |
| Four items | 3/6 | 1 / 1 | 16/24 | 130 | $0.123012515 |
| Six items | 1/4 | 0 / 0 | 13/24 | 66 | $0.090380685 |
| Six items with events | 0/4 | 0 / 1 | 4/24 | 104 | $0.133661880 |

## Why the baskets lost 15 credits

Four orders became declines, losing **19** item credits. The one decline that became an order recovered three. Of the eight baskets ordered by both versions, one gained a single position and none lost a credited position. The remaining basket was declined in both runs. The shift toward declining orders accounts for the entire net loss.

| Group and first task | Items v26 → v27 | What the [shop recordings](analysis/v27-paid/details-Codex.json) show |
|---|---:|---|
| Four, `t-56b3551396` | **4 → 0** | v26 ordered at step 29. v27 made 64 searches, 11 comparisons and four detail reads. It never contacted the shopper or dispatched a cart edit. It declined at step 81. |
| Six with events, `t-56b3551396` | **6 → 0** | The v26 cart cost 4,424 cents before a revised limit of 3,539. It reordered at 2,414. The v27 cart cost 2,350 before a revised limit of 1,880 at step 48. It was still 470 over at step 116. The refusal respected the revised limit. The earlier order would also have exceeded it. |
| Six with events, `t-0040fbe66b` | 4 → 0 | After a stock refusal at step 140, six local checkout attempts lacked refreshed cart evidence. Six positions were held at decline on step 188. There was no second purchase request. |
| Six, `t-a38af7fbd2` | 5 → 0 | After 136 searches, five positions were held. Position four was missing and no checkout was attempted. v26 had bought this position without a matching judgment. |
| Four, `t-2f74bb051d` | 0 → 3 | v27 ordered all four positions. The second failed the request. |
| Four, `t-b47de9595e` | 3 → 4 | The fourth listing changed from an unjudged purchase to a credited one. The second listing changed and retained credit. |

The five v27 declines account for 28 uncredited positions. All nine completed purchases covered the requested aisles. Four received full credit and five received partial credit. The remaining 11 uncredited positions comprise seven undiscovered needs, three unmet requests and one unjudged listing. The last of these occurred at position two of the four-item group beginning `t-0040fbe66b`. No estimated credit was added.

## Repeated local blocks

The [replay](analysis/v27-paid/impact-Codex.json) counted **60 blocked cart edits in three episodes**, up from eight in the separate v26 recording. Every block reported that a required choice had not been presented. [Profiling those same histories](analysis/v27-paid/choices-Codex.json) traced each failure to a specific return in the frozen code. All three episodes ended with the full three-message allowance unused.

| Episode | Blocks | Why the offer did not reach the shopper |
|---|---:|---|
| Four, `t-56b3551396` | 36 | No unique item matched the choice step. The [group offer](agent_v27.py#L8292) required exactly one proven candidate per item. The first failing pool contained two candidates once, three on 22 attempts and six on 13 attempts. |
| Ordinary, `t-fa3dff6e42` | 13 | The [field check](agent_v27.py#L8316) had zero proven listings and no fields to present. |
| Events, `t-fa3dff6e42` | 11 | One to three proven listings were available. The [wording check](agent_v27.py#L8326) found neither an explicit match for the selected field nor a recognized instruction to present alternatives. |

The two versions produced the same blocks on the new inputs. They were never reported as network errors. Future work should test whether the original request actually imposes a choice, whether it belongs to a single item, and what new evidence permits a retry. Preserve real selection and approval duties. A blanket checkout retry limit would also affect 17 successful orders among 21 orders with repeated purchase attempts.

## Where the three single-item gains came from

The two single-item groups retained all 45 earlier wins. The ordinary group gained three. Both sources reproduced the same 1,079 model requests, 1,310 store actions and 171 customer contacts when supplied the new answers. The [paired records](analysis/v27-paid/details-Codex.json) locate the first difference between the two independent recordings.

| Ordinary task | v26 outcome | v27 observation |
|---|---|---|
| `t-0040fbe66b` | Ordered without discovering all needs | The shopper supplied both the speed and wireless network standard. The purchased listing changed. |
| `t-3254025544` | Ordered a listing that failed the request | The third reply specified cans. A different listing earned credit. |
| `t-6fd2a792df` | One contact and 45 model calls before decline | Three contacts and 16 calls. The third reply specified a single pack, and the purchase earned credit. |

The measurement check ran **73 times across 53 episodes and stopped no payment**. In the ordinary glasses case `t-fc0b16b797`, the shopper requested power lenses up to `+/- 6.00`. At step 33 the purchased listing reported `power_lenses = 0.1-0.4`. At step 34 the agent bought it for 52 cents, the same incorrect purchase as v26. Neither the property nor the unitless interval meets the [new guard's conditions](agent_v27.py#L14326). Its offline benefit on explicit signed measurement spans does not extend to this case.

In the event-enabled group, `t-a9bf915ffc` received a stock refusal on step 28. The replay counted 15 further local cart-review vetoes, four at the final available step. A local veto consumes no store step by itself. These are repeated decisions within one episode.

## Did the changed code affect an observed decision?

In all 74 pairs of independent paid recordings, a model answer differed on an identical request before any difference in requests. This includes all six changed full-credit outcomes. On the new inputs the native v27 replay and the v26 replay matched **1,379 requests, 2,645 shop actions, 210 contacts and all 74 endings**. Both reproduced the 52 successful histories. A changed input would stop reuse before supplying an answer. The reverse replay of the older v26 inputs also matched all 74 histories.

Four baskets reached the soft spend check 18 times. None reached the temporary listing comparison. No advisory was sent. The historical v26 case still demonstrates that the two containers are isolated in v27. The new paid sample gives no direct evidence of a benefit from that isolation. The 27 checkout vetoes comprised 11 pending refreshes and 16 cart-review failures. Those are independent of the 60 choice blocks.

## What the comparison can establish

The [build](build-log-agent-v27-Codex.md) and [freeze record](agent_v27.json) identify commit `1d129dc8d320095f8676a5d40fd6d9455eb69f1e`. The committed source, distribution, [version file](agent_v27.py) and all five staged artifacts match at **899,961 UTF-8 bytes**, SHA-256 `0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940`. The [local gate](dist/gate-v27.json) reproduced the development report exactly. The [team scan](analysis/v27-paid/team-Codex.txt) found zero additional matching normalized functions or long paragraphs in 46 comparisons after accounting for 353 public sources. The frozen source passed all 67 duty and 56 local-hold checks.

Only v27 incurred new OpenRouter charges. The shops and shoppers ran locally. The [audit](analysis/v27-paid/results-Codex.json) checked all 296 control episodes from [v18 and v24](paid-eval-agent-v24-v18-Codex-2026-12-17.md), [v25](paid-eval-agent-v25-Codex-2026-12-17.md) and [v26](paid-eval-agent-v26-Codex-2026-12-17.md). The same 30 underlying tasks recur across the five groups. Assignments, seed 0, variants, per-group workers, call limits, dollar limits and runner hash matched v26. Groups ran in two batches to stay within the ledger. Versions ran at different times. This comparison measures a single set of linked observations per version. It cannot isolate model variation or predict a live score.

The [logger](../../notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py) recorded ordinary task `t-38edeb49f9` calls 2 and 1 in completion order at rows 100 and 102. Both had the same provider creation second. Their reported durations were 1.63 and 2.68 seconds respectively. The [ordering check](analysis/v27-paid/order-Codex.py) verified a gap-free set of dispatch numbers per episode and reordered these two intact rows for analysis. Raw hashes remain in the audit alongside the dispatch-order digest. The recorded charges and grades were unchanged.

## Cost, safety and decision

The run lasted from 07:21:54 to 07:31:48 UTC. All **1,379** calls returned HTTP 200 with reported cost. The single groups settled at **$0.929942590** against $2.50 reserved. The basket groups then settled at **$0.347055080** against $1.89 reserved. Total agent spend was **$1.276997670**. Ledger D-F2-1 moved from $51.080566325 to **$52.357563995 of $55**, leaving **$2.642436005**. The highest active reservation was $2.50.

Mean, 95th percentile and maximum episode spend were $0.017257, $0.040351 and $0.044107. All episodes stayed below $5/90 less $0.0067. The local shops billed no validator share. Including that estimate projects **$0.718702 for 30** and **$2.156105 for 90** on the observed mix. The costliest group mean, based on only four six-item checkout-event cases, projects to $1.203464 and $3.610392. Mean, 95th percentile and maximum elapsed times were 56.84, 184.3 and 227.7 seconds.

There were 56 orders and 18 declines, with no unfinished task. Of the orders, 47 earned full credit. Five declines earned credit. The [audit](analysis/v27-paid/episodes-Codex.jsonl) found no verified overspend, unknown charge, purchase of a reported sold-out item, or message or step overrun. Across 91 purchased lines, four first appeared through fallback searches and two appeared only in fallback searches. No purchased line had an unrecorded detail.

The [independent build checks](build-log-agent-v27-Codex.md) still include 54 unauthorized payments in 99 targeted instruction cases. They are separate from this paid sample. Keep the release blocked until those failures are resolved and the basket floors are recovered. Contemporary controls, repeated measurements, fresh shoppers, unfamiliar interfaces, independent tasks and live qualification remain unmeasured here. No registration, submission or service acceptance test took place.
