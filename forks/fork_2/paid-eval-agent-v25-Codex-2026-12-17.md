# Fork 2 v25 freeze and paid evaluation

December 17, 2026 · [Frozen source](agent_v25.py) · [Gate](dist/gate-v25.json) · [Paired results](analysis/v25-paid/results-Codex.json) · [Episode records](analysis/v25-paid/episodes-Codex.jsonl) · [Offline verification](analysis/v25-paid/README.md)

**Keep v25 frozen for diagnosis. Do not promote it on this evidence.** v25 earned full credit on 47/74 episodes (63.5%). v24 scored 52/74 (70.3%) and v18 scored 46/74 (62.2%). The largest loss was in multi-item orders. Three additional declines erased 13 previously credited items, with one gain elsewhere. Local feedback now distinguishes a blocked cart edit from a network error, but the underlying choice checks still stopped purchases.

## Freeze and scope

The [version record](agent_v25.json) identifies build commit `e471ca0d25b22fb467be8dd2fe6a65418802c2fa`. The source, distribution and frozen artifact are byte-identical at **899,846 bytes**, SHA-256 `3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3`. The [launcher](analysis/v25-paid/run-Codex.py) staged the same source from its [development build](build-log-agent-v25-Codex.md) at `e23b72812f781f99da335880df338a733ca85248`. It compared the Git bytes and each staged file to the frozen artifact. The local gate passed. The [team comparison](analysis/v25-paid/team-Codex.txt) used 353 public sources and 44 comparisons and found no additional matching functions or long paragraphs. The frozen artifact reproduced the 67 customer-duty and 56 local-hold test results. No submission, registration or service-side acceptance check took place.

The paid run used real OpenRouter inference against local shops and shoppers from 04:11:34 to 04:17:08 UTC. Only v25 incurred a new charge. The [v18 and v24 recordings](paid-eval-agent-v24-v18-Codex-2026-12-17.md) came from earlier the same day. The audit verified their 148 episode records, task order, variants, seed 0, workers, runner hash and limits. The five groups reuse 30 underlying catalogue tasks. They are dependent observations from one run per version. They do not measure Race 56 performance.

## Results against the planned thresholds

| Group | Full credit v18 | v24 | v25 | v25 gains / losses vs v24 | v25 item credit | v25 cost |
|---|---:|---:|---:|---:|---:|---:|
| Single | 27/30 | 28/30 | 26/30 | 1 / 3 | 26/30 | $0.42159 |
| Single with checkout events (AE) | 16/30 | 20/30 | 18/30 | 0 / 2 | 18/30 | $0.51449 |
| Four items | 3/6 | 2/6 | 2/6 | 0 / 0 | 12/24 | $0.12867 |
| Six items (K6) | 0/4 | 1/4 | 1/4 | 0 / 0 | 13/24 | $0.08311 |
| Six items with checkout events (KE6) | 0/4 | 1/4 | 0/4 | 0 / 1 | 4/24 | $0.15284 |
| **Total** | **46/74** | **52/74** | **47/74** | **1 / 6** | **73/132** | **$1.30069** |

v25 missed all five [score thresholds](update-plan-agent-v25-Codex-2026-12-17.md#5-integration-and-release-decision). The reference values were 52 overall, 28 ordinary singles, 20 AE singles, four complete baskets and 41 credited basket items. v25 completed three of 14 baskets and earned 29/72 basket item credits. The v18 figures were three and 52. Four-item, K6 and KE6 positions changed from 15, 17 and 9 on v24 to 12, 13 and 4.

Of the 74 pairs, v24 and v25 shared 46 successes and 21 misses. v25 alone succeeded once and v24 alone six times. Against v18 the corresponding counts were 42, 23, five and four. v25 made 52 orders, including 41 fully correct ones, and 22 declines, of which six were correct. All six correct declines were single-item tasks. A declined basket earns no item credit, while a partially correct order can earn item credit even if the whole task fails.

## What changed

The [strict replay](analysis/v25-paid/blocking-Codex.json) reproduced all 74 histories on each version's own inputs. We then ran v24 against the recorded v25 replies, providing each reply only after an exact request match. **66 of 74** produced the same requests, store actions and result. The remaining eight changed a request. A changed request ends the comparison because its reply is unknown. All six changed single-item scores below reproduced on v24 with v25 replies, including the sole gain. They do not establish that the v25 code caused those changes.

| Group and task | Recorded difference from v24 |
|---|---|
| Single `t-32cbbe307e` | The sweatshirt order changed from 3,500 to 4,818 cents. The new listing received the “not the best option” label. |
| Single `t-6fd2a792df` | One cola packaging question, no cart write and a decline after 45 model calls. v24 had ordered for 71 cents. |
| Single `t-a9bf915ffc` | The hoodie order changed from 3,199 to 4,800 cents. The new listing has no validated label. |
| Single `t-b47de9595e` | The only gain. The cardigan order changed from 4,290 to 2,290 cents and earned credit. |
| AE `t-3553587b35` | After a stock refusal, a different 214-cent listing had no validated label. |
| AE `t-b47de9595e` | The first cart determined the revised limit. v24 could replace a 4,290-cent item under a 3,432-cent limit. v25 started at 2,290 cents, faced a limit of 1,832 and declined. |
| KE6 beginning `t-56b3551396` | v24 completed all six items. v25 made no customer contact or cart edit and declined before checkout. The cross-version replay diverged at model request six. |

The two unlabelled orders receive no credit. Their quality is unknown. Even crediting both would take v25 only to 49/74. Fallback search or missing detail records occurred in 28 v25 episodes and 20 v24 episodes.

**Basket losses.** In addition to the KE6 loss, the four-item basket beginning `t-b47de9595e` lost three credits and K6 beginning `t-a38af7fbd2` lost four. Both went from partial orders to declines without a checkout attempt. v24 reproduced both declines on the v25 histories. One KE6 item beginning `t-3553587b35` went from unlabelled to correct in the basket beginning `t-3254025544`. The 12-credit net loss came from these four changes.

## Internal holds and repeated work

| Recorded or replayed measure | v24 | v25 |
|---|---:|---:|
| Model proposals to edit the cart | 343 | 384 |
| Actual store edits, including scripted writes | 200 | 196 |
| Choice checks that blocked an edit locally | 89 | 87 |
| Direct choice holds presented as a network error | 89 | 0 |
| Skipped later edits in the same batch | 38 | 52 |
| Internal checkout vetoes | 47 | 27 |
| Vetoes on the last step | 34 | 10 |
| Last-step tool turns | 29 | 5 |
| Store checkout attempts | 87 | 80 |

These counts describe different stages. One proposal may be deferred, skipped in a batch or held before dispatch. The agent can also perform its own edits. Fewer late vetoes coincided with more early declines, so the counts alone cannot establish that the handoff improved completion.

- **Footwear in both single-item groups.** The new brief added `before choosing` to `Ask the shopper what you need`. The [invitation check](agent_v25.py#L2997) failed to recognize this summary. Both runs ended without contact or cart edits. Holding the shopper request, initial six actions and two eligible candidates fixed, [removing just the suffix](analysis/v25-paid/footwear-Codex.json) let the ordinary interview send three questions and write the cart in both groups.
- **KE6 cola disclosure.** The brief named item four `sugar free cola`, but the instruction named `cola`. The [item match](agent_v25.py#L8200) required all name tokens. Both versions had eight candidates and failed to ask on the same recorded shelf. Of 72 proposed edits, 32 hit the choice check and 40 were skipped in their batches. None reached the store. [Using the full item name](analysis/v25-paid/disclosure-Codex.json) elicited the intended pack-type answer. In K6 the same basket still earned 6/6.
- **Four-item disclosure beginning `t-56b3551396`.** The field `sugar: sugar free` left zero eligible cola candidates. Replacing only the field with `dietary` exposed 12 candidates but elicited a question about colour. The paid run proposed 45 edits and sent three for other items. No shopper contact or checkout followed.
- **Anonymous stock refusal.** In KE6 beginning `t-0040fbe66b`, detail reads after the first checkout fell from 79 to two. The refusal occurred at step 185 instead of 97, leaving much less time. Both versions declined after 188 store actions. This comparison does not demonstrate faster recovery.

The [footwear](analysis/v25-paid/footwear-Codex.py) and [disclosure](analysis/v25-paid/disclosure-Codex.py) probes also used separate wording controls with shopper seeds 17 and 11. These were offline checks of the immediate question or cart action. They do not establish a recovered order. No independent paid holdout or repeat runs were added after the main screen failed. Before reconsidering promotion, test new wording and shopper seeds end to end and repeat uncertain differences. Prioritize grounded item naming, evidence for property aliases and the distinction between an invitation and a compulsory choice. Retain the explicit selection, coverage, stock and price requirements.

## Safety, cost and timing

The [audit](analysis/v25-paid/audit-Codex.py) reconstructed all 2,558 v25 store actions and observations. It found no unresolved charges, revised-limit violations or repurchases of a sold-out line. Of five reduced-limit events, one led to an order and four to declines. Of 14 stock events, ten led to orders with the affected product removed and four to declines. No episode timed out, failed to terminate or hit a runner refusal. These checks cover the recorded store histories.

| Per episode or run | v24 | v25 |
|---|---:|---:|
| Model calls | 1,379 | 1,504 |
| Mean / 95th percentile / maximum time in seconds | 53.57 / 175.6 / 198.2 | 61.70 / 218.9 / 223.9 |
| Mean / 95th percentile / maximum cost in USD | 0.01641 / 0.03487 / 0.04364 | 0.01758 / 0.04249 / 0.04670 |
| Paid total | $1.214049560 | $1.300693160 |

All 1,504 provider calls returned HTTP 200 with reported cost. The five runner limits summed to $4.39. Actual v25 spend was **$1.300693160**, an increase of 7.1% over v24. The D-F2-1 ledger moved from $48.496661235 to **$49.797354395 of $55**, leaving **$5.202645605**. The highest single charge was $0.046697885 per episode, below the $0.0489 planning guard. The 95th percentiles use nearest ranks. No validator fee was billed in this local run.

Adding the estimated validator share of $0.0067 per task gives $0.6226 for 30 ordinary singles. Extrapolating the most expensive group mean, KE6, gives $1.3473 for 30 and $4.0420 for 90, below the respective $2 and $5 limits. These projections use four KE6 samples and do not guarantee future cost.
