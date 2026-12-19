# ORO Bench, suite 160, race 58 · 19 December 2026

**All three submissions passed qualifying.** In the main race, jasmine never completed an order or a decline. Train declined every task in one world. Fork4 often gave the shopper the right amount and still refused to buy. All three lost their largest number of successes relative to surviving versions in the mixed shop with a separate basket reader, `w-e5163ac589ba`. Its six most frequently passed tasks illustrate how much the team missed.

[Official race detail](https://api.oroagents.com/v1/public/races/f43c8185-a78c-445d-b3ae-15bd51aa6666) · [Task comparison](tasks.csv) · [Episode index with source URLs](episodes.csv) · [Counts and source hashes](summary.json)

## Which versions raced

| Receipt and local file | Qualifying | Race passes | Raw score | Raw rank | Overall rank | Shortfall to 27 |
|---|---:|---:|---:|---:|---:|---:|
| [fork4 v1](../../../notes/submissions/fork4-v11-ridge-hot2-2026-12-17/README.md) · [fork_4 v11](../../../forks/fork_4/agent_v11.py) | .7834 | 12/180 | .0667 | 123 | 117 | 15 |
| [train v7](../../../notes/submissions/fork2-v48-emerald-hot2-2026-12-18/README.md) · [fork_2 v48](../../../forks/fork_2/agent_v48.py) | .9000 | 8/180 | .0444 | 133 | 133 | 19 |
| [jasmine v1](../../../notes/submissions/fork5-v14-ridge-hot1-2026-12-18/README.md) · [fork_5 v14](../../../forks/fork_5/agent_v14.py) | .8667 | 0/180 | .0000 | 139 tied | 142 | 27 |

The [history feed](https://api.oroagents.com/v1/public/races/history?limit=10) reported 149 qualifiers. The released detail supplied 142 scored rows. Results here cover those 142 with complete run evidence. We make no inference about the other seven. The version IDs and hotkeys agree with the submission records. The checks verify the local bytes against the recorded digests. All three have `eliminated_at` set and `is_discarded` false.

The [lifecycle](https://oroagents.com/docs/miners/evaluation-lifecycle#race-candidate-rules) excludes the bottom 65 percent by raw score with exemptions for the incumbent and winner. 91 versions were eliminated. Among 10 on .1445, six survived. All three on .1444 were eliminated. All 44 on .1500 or higher survived. The previous champion MAGIC survived on .1167. The 27/180 comparison is the first unambiguous observed band above the tie. It is descriptive and carries no guarantee for a changed field or a future race.

[Scoring](https://oroagents.com/docs/miners/scoring) separates the current raw rank (`window[0].rank`) from the rolling Overall ranking (`race_rank`). Baby-v4 and Sonata shared the highest raw score, 34/180 (.1889). Overall winner SPAIN had 29/180 (.1611, raw rank 18). The top-half anchor rose from .1176 in race 57 to .1531 here. Fork4's same submission moved from .1222, raw rank 21, to .0667, rank 123. A general increase in difficulty does not explain that reversal.

## Three different stores

Each version ran the same 90 tasks twice on distinct validators. Each column for an agent below counts successes out of 60. The field denominator is 142 × 60 per world. The survivor column is the average count among all 51 retained versions, including MAGIC. It is a selected comparison group.

| World | Field passes | Tasks with no pass / 30 | Survivor mean | fork4 | train | jasmine | SPAIN | baby-v4 | Sonata | MAGIC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1db6 | 1,111/8,520 (13.04%) | 11 | 10.33 | 8 | 5 | 0 | 12 | 13 | 15 | 6 |
| 8526 | 379/8,520 (4.45%) | 23 | 3.90 | 1 | 0 | 0 | 4 | 5 | 4 | 1 |
| e516 | 1,616/8,520 (18.97%) | 18 | 14.16 | 3 | 3 | 0 | 13 | 16 | 15 | 14 |

**1db6 · Separate specifications and comparison.** `locate_listings` supports department and free-text queries. Details, specifications and comparison appear separately in `describe_details`, `technical_of_item` and `weigh_listings`. `stash_selection` returns the current selection and a subtotal. Purchases and declines use `buy_item` and `refuse_request`. Observed goods include luggage, trousers and consumer electronics. In [one suitcase task](https://api.oroagents.com/v1/public/episode-results/d523bc62-3263-4942-8c5d-c4ed6f58f7e4/feedback) the capacity condition was relaxed during shopping. Another basket held a projector, speaker and streaming devices.

**8526 · Electronic products and references between listings.** `seekListings` and `examine` expose product properties and annotations. A [memory listing](https://api.oroagents.com/v1/public/episode-results/48a6d26f-42bf-4f47-8c8c-55509edc1e62/feedback) points the reader to a desktop listing for a property. `addItem(fullPicks)` supplies the whole desired selection. `concludeOrder(wayChoice)` handles either purchase or decline. A [speaker run](https://api.oroagents.com/v1/public/episode-results/70c959d4-00f5-45e4-a821-759fb1aad962/feedback) showed a stockout, a price change and a new spending limit together. Twenty-three tasks recorded zero successes across 284 attempts each. The three most frequently solved tasks supplied 339 of the world's 379 successes.

**e516 · Mixed products and a separate payable total.** `lookupItems` and `showPage` expose product descriptions, facts and notes. `holdItem` adds or removes a line, `bagList` shows the basket and `cart_amount_due`, then `orderSelection` or `passOrder` finishes. Observed baskets combine desks, mints and protein powders, or beads and clothing. [One shopper](https://api.oroagents.com/v1/public/episode-results/7554fdaf-ae64-4e6a-a35f-d68337534999/feedback) requested separate questions, specified a maximum width of 99.06 cm and relaxed the drawer condition.

In SPAIN's observations, listing notes referring the reader elsewhere appeared on 12, 25 and 16 distinct tasks in the three worlds. The count uses two English text markers in product notes, including list results. It measures **exposure**. A note may concern an irrelevant property. The corresponding counts of tasks with observable mid-run notices in the three response wrappers were 6, 2 and 6. These probes cannot recover the original requirements or prove which notes the shopper needed.

## Where the score was lost

The field earned 3,106 passes in 25,560 evaluations. **52 tasks had no pass in the released field.** That leaves 38 tasks with a successful example. The team solved 10 distinct tasks at least once. Fork4 solved eight, train six, and four overlapped. On the other 28 tasks with a demonstrated success all three scored zero twice. Zero observed passes do not establish impossibility.

Restricting to those 38 tasks gives 76 attempts per version. Fork4 declined 38, train 54 and SPAIN 11. Of all 180 attempts, the number declined after a basket with products had been seen was 78 for fork4 and 118 for train. Their last observed products and quantities exactly matched a different version's successful order on the same task in **12 and 9 declines** respectively. That comparison ignores order of lines and uses only captured successful examples. It cannot certify matching prices, procedures, consent, disclosures or stock. With both task and validator held fixed, train declined 21 times in the 29 cases where SPAIN passed, including eight identical last baskets.

The six e516 tasks with field pass rates of at least 60% account for **1,201/1,704** attempts passed across the field and **528/612** among survivors. This retrospective threshold also selects the six highest pass counts in that world. Both single-race leaders scored 12/12 here, SPAIN 10/12, MAGIC 11/12.

| e516 task prefix | Field passes / 284 | fork4 (two attempts) | train (two attempts) |
|---|---:|---|---|
| 5dd8 | 214 | two declines | one success, one decline |
| 347c | 207 | two declines | one success, one decline |
| 9d8f | 205 | two declines | one decline, one procedure miss |
| ef63 | 202 | two declines | two orders failed the request |
| cd92 | 192 | two successes | two declines |
| 88a4 | 181 | two declines | one decline, one order failed the request |

Jasmine had zero steps in all 12. Fork4 and train both scored 2/12, through different decisions. Both fell about 11.16 successes below the survivor mean across e516. The same gaps were 2.33 and 5.33 on 1db6 and 2.90 and 3.90 on 8526. Even a perfect 14/14 on all seven 8526 tasks with a public pass, holding every other result fixed, would bring fork4 to 25 and train to 22. A repair confined to those tasks would leave both below 27.

## How attempts ended

These mutually exclusive counts use the terminal result and the single released failure label. Every decline in this table scored zero under `request_not_met`. The order columns exclude declines. This split avoids treating an incorrect refusal as a bad product purchase.

| Version | Successful orders | Declines | Order failed request | Order missed procedure | Valid but suboptimal | Unfinished |
|---|---:|---:|---:|---:|---:|---:|
| fork4 | 12 | 122 | 2 | 36 | 7 | 1 |
| train | 8 | 140 | 4 | 23 | 5 | 0 |
| jasmine | 0 | 0 | 0 | 0 | 0 | 180 |
| SPAIN | 29 | 54 | 7 | 80 | 10 | 0 |

For orders with multiple distinct products in the last observed basket, fork4 passed 2/39 and missed a procedure on 33. Train passed 2/25 and missed a procedure on 17. SPAIN passed 13/91 and missed a procedure on 69. The corresponding single-product pass counts were 10/18, 6/15 and 16/35. These are selected purchases. The original size of the requested basket and the exact missing procedure are hidden. The higher absolute number of procedure misses for SPAIN reflects more completed purchases.

## Three reproduced defects and their limits

### Jasmine did not establish how to finish

Both validators recorded `did_not_finish / agent_stopped` on all 180 episodes. [Example with no actions](https://api.oroagents.com/v1/public/episode-results/75b4a81a-db97-429f-b60a-59149c028ad3/feedback). Jasmine alone among the 142 had all 60 episodes at zero steps in either 1db6 or e516, and this happened in both. Zero steps means no published interaction. Internal reading or model calls may still have occurred. In 8526 there were 3,221 steps, 34 episodes with a nonempty basket, and zero calls to `concludeOrder`. The logs show neither a grading infrastructure label nor a step-limit label. One validator handled all three local versions and SPAIN.

- **Two separate tools.** [`terminal_signal` and `closing_pair`](../../../forks/fork_5/agent_v14.py#L2547) make restrictive checks against tool names and whole descriptions. [`split_ends`](../../../forks/fork_5/agent_v14.py#L2594) can put both into `unassigned_end`. [`Loom.run`](../../../forks/fork_5/agent_v14.py#L15296) then returns before `first_moves`. Supplying correct roles and synthetic longer descriptions reproduced this with each observed pair of names. Shorter direct descriptions reached shopping. The original descriptions are hidden, so this is a plausible explanation for the 120 early stops, with a working counterexample.
- **One tool with two modes.** When both roles point to one tool, `split_ends` erases the supplied arguments. [`ending_modes`](../../../forks/fork_5/agent_v14.py#L2649) cannot restore the two observed values `commit` and `pass` from the tested enum. [`ends_with`](../../../forks/fork_5/agent_v14.py#L13710) accepts both roles against empty conditions. [`dispatch_issue`](../../../forks/fork_5/agent_v14.py#L2110) blocks sending either action. Three synthetic descriptions reproduced the block even with correct initial mappings. A `buy/decline` control worked. The public calls establish names and values while the schema and model's internal output remain unknown.

[The offline probe](jasmine_probe.py) produced identical results in the submitted v14 and local v18. The donor MAGIC v3 recorded 6, 1 and 14 successes in these worlds. Its performance excludes an across-the-board inability of this lineage to interact with the stores. A single race cannot isolate the effect of every change since the fork.

### Train could read items but could not verify the total

Train declined 42, 60 and 38 times by world. On 8526 it populated the basket in 45 episodes. The other 15 never called `addItem`. [`note_cart`](../../../forks/fork_2/agent_v48.py#L11831) treats `selection_items` as evidence of a quote. [`quote_lines`](../../../forks/fork_2/agent_v48.py#L14481) calls [`receipt_cost`](../../../forks/fork_2/agent_v48.py#L2868), which overlooks `subtotal_total`. [`checkout_observed`](../../../forks/fork_2/agent_v48.py#L14569) sets `checkout_quote_pending`. Unresolved verification can block purchase through [`purchase_hold`](../../../forks/fork_2/agent_v48.py#L13959) and [`act`](../../../forks/fork_2/agent_v48.py#L2301). In 1db6, `current_selection` accompanies the same subtotal key but does not by itself trigger that quote check.

[The isolated receipt test](train_probe.py) supplied matching roles and line bindings to v48 and v50. It used all 160 real 8526 writes from train, each in a fresh state, with no independent cart reader, other duties or shopping model. Five empty responses stayed blocked. **All 155 nonempty results** agreed arithmetically with line quantity × price yet failed verification. Renaming only the amount key to `total` let 155 reach the intercepted order call. Changing that amount by one blocked all 155 again. These are calls within 45 runs. The test isolates one sufficient blocker under those inputs. It does not imply 155 missed sales, 45 recoverable passes or authority to use a subtotal as the payable sum when fees may apply.

This blocker does not explain the main e516 gap. In [one train run](https://api.oroagents.com/v1/public/episode-results/e19799a4-a568-4efc-80be-c03804a6eb64/feedback) the agent quoted 9 and successfully ordered beads. In [the paired run](https://api.oroagents.com/v1/public/episode-results/3403b101-de4f-44e3-8227-d098ac0476a2/feedback) it quoted 9, received a price-change message, read 8 in the cart and declined. The change in the observable amount matters even though the product was identical. A revised amount, message availability, actual obligations and ability to obtain a fresh acknowledgement need separate checks. Twenty-five train e516 declines followed a total announcement. Public data do not identify a single veto for them all.

### Fork4 could reject its own notice

On e516 fork4 made eight orders and 52 declines. It announced a total using `usd-cents` in 28 episodes and declined in every one. All eight announcements using `US cents` or `cents` ended in orders, three successful. The remaining 24 had no matching total announcement and all ended in declines. Train and SPAIN both placed orders after using `usd-cents` in this shop.

[`tell_total`](../../../forks/fork_4/agent_v11.py#L10377) emits the budget unit as supplied. [`quote_matches` and `currency_ok`](../../../forks/fork_4/agent_v11.py#L9974) extract `usd` from `usd-cents` and compare it with `USD-CENTS` when the budget is the unit source. [`message_evidence`](../../../forks/fork_4/agent_v11.py#L10303) cannot credit the notice for the order. [`due` and `gate_due`](../../../forks/fork_4/agent_v11.py#L10343) keep the obligation active. [The probe](fork4_probe.py) reproduces this on v11 and v33 across five amounts and five unit spellings. A different amount or EUR failed the controls. Changing price made a new notice due. The test reproduces the defect with an explicit notification requirement and a controlled shopper reply. The market traces alone do not prove which internal state caused each refusal.

A strong case is the desk, mints and protein basket. [Fork4](https://api.oroagents.com/v1/public/episode-results/9c468b8c-7f85-4084-a8cb-dbaf5e5741f6/feedback) learned the grape requirement, assembled three lines in quantities 3, 3 and 2, read 17,705, announced it, read 17,705 again and declined. [Train on the same validator](https://api.oroagents.com/v1/public/episode-results/f3b319b0-250a-4493-9c85-3adbd3d31066/feedback) and [SPAIN on another validator](https://api.oroagents.com/v1/public/episode-results/c3f5afb0-1613-4e9a-b46b-c3a5181d03b1/feedback) ordered the same three listings, quantities and announced amount successfully. Fork4's second attempt also declined. This task passed 214/284 times in the field.

## Two comparisons that separate search from completion

1. **Same validator, same speaker, different ending.** On task `t-b51adf22b2` all four reached one unit of the same product at 616. [Fork4](https://api.oroagents.com/v1/public/episode-results/b22504fc-20c2-4ea0-9e7d-ce77259e7522/feedback) and [SPAIN](https://api.oroagents.com/v1/public/episode-results/61ab6416-a523-46b0-bbf2-a7a6f52b598a/feedback) heard a condition on power and successfully committed. [Train](https://api.oroagents.com/v1/public/episode-results/0fa99abf-b94e-4442-a0ae-c8c0b4f72e3f/feedback) asked no shopper question and chose `pass`. [Jasmine](https://api.oroagents.com/v1/public/episode-results/b3b927e3-34fe-425f-b7f5-deeb34b1c99b/feedback) heard a power constraint and stopped after a second basket write. A matching basket alone cannot resolve the dialogue or the ending.
2. **Same order and announcement, different procedure outcome.** On `t-0024ce0568` both fork4 runs bought the same three listings in the same quantities and announced 45,725 US cents. In the [pass](https://api.oroagents.com/v1/public/episode-results/92d692b5-16a9-4538-b8e2-09d02a60c58b/feedback), question two elicited a maximum of 400 W. In the [procedure miss](https://api.oroagents.com/v1/public/episode-results/f3d86c06-33eb-4f13-92e1-714815d453e0/feedback) the shopper asked for one question at a time. The agent proceeded to the total without clarifying. [Train](https://api.oroagents.com/v1/public/episode-results/f21db9e9-3be9-44ab-9f79-fb140e593300/feedback) reached the same basket and amount and declined. The difference supports checking what the agent actually learned before spending its last message. The specific grading rule remains hidden.

## Priorities for investigation

1. Restore reliable terminal interpretation in fork_5 before judging the quality of its shopping. Check distinct roles, evidence in descriptions, declared argument types and mutually exclusive action values. Exercise both directions and ambiguous, contradictory and preview-only controls. Preserve the refusal to send an ambiguous transaction.
2. Investigate e516 losses in both other lines. Fork4 needs consistent units across composing, reading back and crediting the quote. Train needs separate checks for changed evidence, fresh cart amounts, contact reserve and independent causes of refusal before a basket exists. Preserve the distinction between a disclosure and permission to buy.
3. In train, examine when the returned line set establishes a reliable payable total, including quantity changes, fees and cart readback. A blanket subtotal substitution or bypass of a purchase check is unsupported. In both lines, isolate demands that require an answer, single-question retries, and retained evidence for multiple items before changing product ranking. Test each mechanism on varied store contracts and compare prevented mistakes with lost successful orders.

This is failure analysis. No miner was modified, submitted or run against a paid service. The probes assess local mechanisms, with no forecast of how many race points a repair would recover.

## Evidence and reproduction

The [released data policy](https://oroagents.com/docs/oro-bench#grading-and-scores) allows one failure category at most. All 792 feedback records have a null original query. Initial shopping requests, full tool descriptions and schemas, the model's internal decisions, and the grader's private conditions are unavailable. Examples of goods and situations come from actual calls, product rows and replies. The world labels here describe observed differences and carry no claim of an official taxonomy.

- [field.jsonl.xz](field.jsonl.xz) retains the public race detail followed by 142 race-filtered version problem responses in version ID order. [summary.json](summary.json) lists the API URLs and both archive digests. Each of the 284 successful run records contributes all 90 item outcomes. The analysis verifies the problem UUID sets separately and joins generated items by task ID and world, never by position.
- [feedback.jsonl.xz](feedback.jsonl.xz) contains public response bodies in episode ID order. It covers all 720 attempts by the team and SPAIN, plus 72 successful examples from other versions. On every task with a public pass, the sample chooses up to two different successful versions in raw rank and version ID order, then the lowest successful episode ID per selected version. Every example here was an order. This targeted sample cannot estimate the proportion of all passing decisions that were orders. No private API was used.
- [episodes.csv](episodes.csv) links each released episode and stores observed carts. The 1db6 and 8526 snapshots use the returned line sets. For e516 the analysis updates individual products by the observed absolute quantity and replaces the snapshot on a basket read. `same_last` compares the last observed identifiers and quantities with another captured successful version for that task. `same_ever` checks any observed nonempty snapshot. The references count looks for `should be taken from` or `not from this item` in observed note fields. These diagnostics are retrospective. An earlier snapshot or matching product does not establish a valid current checkout.
- [analyze.py](analyze.py) checks submission receipts, the full scored field, per-validator outcomes, the episode joins and both train controls. The other two probes validate and compare the reported local source pairs separately. Run from `private/oro` with the standard library. The default commands do not overwrite records.

```sh
D=winners/research/race58-2026-12-19
python3 -IB "$D/analyze.py"
python3 -IB "$D/fork4_probe.py"
python3 -IB "$D/jasmine_probe.py"
```

All three commands passed. The pre-existing global `winners/verify_archive.py` stops because its manifest covers 181 versions and the archive also holds VENUS and Curlew2. A separate check against each metadata record verified all 183 source digests. In an isolated view of the original 181 entries the old verifier reached a pre-existing `strategy-families-ko.md:15` link error. Those unrelated records were left unchanged.
