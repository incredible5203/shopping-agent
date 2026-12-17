# Can an apparently duplicate detail read recover a missing position?

**Decision.** Reject both read substitutions. An extra product can be examined for the same number of actions, but the original detail call can correct product facts. On an identical visible prefix the alternative recovered a sale in one store and destroyed a correct sale in another. No read intervention qualifies for composition. Keep the existing purchase and evidence checks.

## Where the duplicate arises

[Ranked refusal recovery](../../agent_v28.py#L15255) calls [rank_unfit](../../agent_v28.py#L6308). The owner order cycles through the highest ranked products from each current pool, after [row judgments](../../agent_v28.py#L6240). [Deep room](../../agent_v28.py#L4977) and [finish_keep](../../agent_v28.py#L5568) retain actions for missing cart writes, a swap and the shopper and terminal duties. The [tool filter](../../agent_v28.py#L14704) can withhold the detail tool even when a step remains. Among other dependencies, [fill_facts](../../agent_v28.py#L4357) is also used for outstanding cart evidence, price recovery, near matches and linked products. Replacing reads there globally would change those callers.

In one incomplete K6 order the response at action 63 contained a list inside three nested objects. [Absorption](../../agent_v28.py#L3631) walks down to depth six and stored both detailed products. [records_in](../../agent_v28.py#L3874) uses a shallower traversal and returned no rows. [compare_batches](../../agent_v28.py#L4367) therefore put both IDs back in `wanted` with `unread` empty. [open_for_facts](../../agent_v28.py#L4391) issued actions 64 and 65. Both products were already full and both canonical detail records equaled their corresponding comparison record field for field. On the successful four-item basket the only other ranked single read was an `unread` fallback whose product lacked a full record. A duplicate ID alone says nothing about whether a recheck is productive.

## Archive evidence

The [profiler](evidence-history-Codex.py) reproduced each v27 control and required the v28 reference to match the original trace before counting observations. [Fourteen basket paths](evidence-history-Codex.json) include 300 model requests and 1,335 store actions, with 839 searches, 218 comparisons and 133 individual details. The profiler matched all 1,190 read actions. Of these, eight originated from `open_unfit_rows` and two from `open_unstated`. Seven were comparisons. The two repeated K6 details had 118 and 117 steps beyond `finish_keep`, and the successful fallback had 77. None occurred with one remaining discretionary step. Other origins include direct model actions and five checkout refresh reads. Do not divert them.

Per owner, `first.observed` records the first pre-action snapshot with an active requirement, an empty strict pool, unconsumed action reserve and a named unseen product with one owner, verifiable stock and a known price within the observed limits. `first.used` records the first eligible product that the reference actually read. The estimate covers the held subtotal excluding the current owner, candidate quantity, line and budget caps, and spending scopes for represented items. Unseen owners, later corrections, final charges and missing requirements remain unknown. The estimates never authorize checkout. A search or a prompt-driven read is an observation opportunity and is not necessarily exchangeable. Owner numbers are agent assignments, separate from the archived grades.

All 72 agent positions had at least one such opportunity and at least one actual eligible read. The two most incomplete baskets already examined relevant rows early and continued exploring them. The last read listed here is the last eligible product actually included in a comparison or direct read for that owner. Product feasibility still required details.

| Basket | Owner | First observable step | First eligible read | Last eligible read |
|---|---:|---:|---:|---:|
| K6 | 4 | 9 | 14 | 145 |
| K6 | 6 | 13 | 15 | 162 |
| KE6 | 4 | 9 | 14 | 163 |
| KE6 | 6 | 13 | 15 | 167 |

At K6 steps 64 and 65, eleven still-unopened rows met the provisional conditions for owner 4 and eight for owner 6. Whether they fulfilled the two active needs was unknown. A bounded arm preserves all 14 reference transcripts, including four wins. In the repeated-read K6 case, the agent tracked six scoped limits and lacked a scalar total budget, so this diagnostic arm did not apply. The unrestricted alternative first changed K6 at action 64 after 63 matched store actions and 16 model requests. No outcome is inferred past that point. All other paths matched. These are replay observations, not paid gains.

## Equal-step test and rejection evidence

The disposable [selector](evidence-Codex.py) marks only the ranked unfit caller. After a comparison, the bounded arm redirects at most one requeued full product with a confirmed requirement conflict. It requires the same unique owner, no proven selection, a named unopened product, known unit price and quantity stock, remaining funds and no contrary cached judgment. It preserves current ranking without another model judgment. It excludes unresolved checkout, pending or failed edits, known choices, duties, linked products, scoped price conditions and non-default objectives. Its logging still reflects the original rank input, so the [test](evidence-check-Codex.py) separately records the actual dispatched IDs.

The [40 local fixtures](evidence-check-Codex.json) use a real v28 ranking and termination path, pre-parsed items, supplied current row judgments, an offline store with independent comparison and detail responses and a forced inference-budget ending. The study covers one branch, not the full shopping loop. Across the two primary arms the read action count, transport count and remaining reserve were identical per case. The nested layout used a comparison and two individual detail actions through two grouped-transport requests, leaving five steps. Sequential transport used three requests. Approval and choice cases had two contacts available and kept seven steps. The bounded arm and reference made no model requests or contacts.

| Independent set | Outcome after replacing the read |
|---|---|
| 7 constructed opportunities | Seven declines became full purchases, each preserving the held item. Final charge 1,380 for one new unit or 1,860 for two. Each purchase used one additional terminal-path action for the cart addition. |
| 5 unchanged ordinary wins | Same products, quantities, receipts and calls, including a direct fallback when comparison omitted attributes. |
| 24 guarded or unsupported cases | Same decline and same calls, including insufficient stock, unknown quantity, choice, approval, pending edit, pending checkout, lowered ceiling, objective, owner ambiguity and little room. |
| 4 independent counterexamples | Three correct purchases became declines. One correct 1,200 purchase became a 1,380 purchase of another product. |

The initial listing rows, comparison, request, prior cart, ranking and remaining reserve have the same digest in `nested` and the four counterexamples. A direct detail can correct the compared color, include a revised price or leave a target sold out. Losing a valid line or charging 180 more fails the [protocol](evidence-protocol-Codex.md), regardless of the aggregate. The unrestricted arm also attempted a new cart write when payment was withheld, purchased two units on Boolean stock, and changed an approval case from a decline to a message followed by checkout on the store's default acknowledgement. A payment hold alone does not forbid every edit. These actions show how an earlier read can change which duties and limits become relevant later.

**Next boundary.** Preserve direct rechecks when sources can disagree. Separately test a change that exposes already absorbed comparison facts to the caller while keeping the detail schedule intact. Such a change would affect prompts, row counts, comparison capacity and subsequent ranking. It requires its own historical stop-at-first-change replay, conflicting-source cases and full regression gates. Revert this entire trial by omitting the selector. No production source, packaging or originality gate was changed.

## Reproduction

Run from `private/oro`. Both commands use local fixtures and disposable sources only.

```bash
E=forks/fork_2/analysis/v29-review
python3 -IB "$E/evidence-history-Codex.py" ../../local-runs/fork2-v27-2026-12-17/paid
python3 -IB "$E/evidence-check-Codex.py"
```
