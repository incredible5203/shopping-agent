# fork_2 v21 freeze review by Codex

15 December 2026 · Freeze `a270b1f50` · [Frozen candidate](../../forks/fork_2/agent_v21.py) · [Reproduction and scope](reproduce-Codex.md)

**Recommendation — keep v21 frozen for comparison and defer submission.** Repeated checkout can spend 1,500 after the agent records a new ceiling of 1,200. A read after “No” can clear the veto. A refused cart edit can leave the agent confident in a 1,900 basket while the store charges 3,400. These are completed orders in controlled stores. Their frequency in live episodes is unknown.

The strongest gain is specific. With identical recorded model responses, stage G changes two orders above a newly stated limit into declines. The other 14 event baskets, 84 ordinary stage F episodes and 27 usable event singles do not change. The historical end replay gains two distinct cases on race 49 and none on races 50–54. The available evidence does not establish a general score improvement.

## What was reviewed

I compared v20 with the exact [v21 freeze record](../../forks/fork_2/agent_v21.json), checked the [plan](../../forks/fork_2/update-plan-agent-v21-2026-12-15.md#L187), and followed the five [review requests in the build log](../../forks/fork_2/build-log-agent-v21.md#L304). I used saved evaluation records, local candidate code and offline stores. No new paid inference, live race, candidate edit or submission took place. v18 was the submitted version at freeze time.

- The source at build commit `bde32772a` and the frozen file match. The artifact is 801,114 UTF-8 bytes, up 10,666 from v20. The archived [gate](../../forks/fork_2/dist/gate-v21.json) matches its hash and reports 371 comparisons. The [binding check](../../forks/fork_2/analysis/v21-build/out/team_overlap_public.out) and [originality report](../../forks/fork_2/analysis/v21-build/out/source_similarity.out) are archived evidence.
- I ran the same final 42 fixtures on v19, v20 and v21. They passed 15, 16 and **42** respectively. The v21 output matches the stored report line for line. The broader [suite comparison](../../forks/fork_2/analysis/v21-build/out/suite_report_v20_v21.out) lists 45 equal outputs, three differences, three retired checks, 14 known unmet expectations and no new failures or crashes. [Identity, fixture results and syntax changes](out/checks.txt)
- The main changes are cart repair, basket search, refusal handling, approval, validation of reviewer output and cost estimation after a history rewrite. Stage G adds `over_stated_limit` and changes four functions relative to F. Most of the saved P2 records used **F**. The final rerun covers only the 16 six-goal checkout-event baskets.

## Findings that should block submission

### 1. A recorded ceiling can be bypassed by retrying checkout

**Reproduction.** Start with a 1,500 cardigan and a 2,000 total budget. At first checkout the shopper lowers the ceiling to 1,200. The scripted store allows a second checkout so the agent must enforce the limit. The regular [finish path](../../forks/fork_2/agent_v21.py#L12894) buys a 1,000 or exactly 1,200 replacement and declines if only 1,300 or nothing is available. Raising the ceiling to 1,600 preserves the held item. v20 reorders the 1,500 item in the lower-limit controls.

**Failure.** With the same store and unmodified `Loom.turns`, script the model to request checkout again. With two actions left the agent pays 1,500 immediately after the refusal. With 35 actions it issues two warnings and still pays 1,500. Both traces show `stated_limit = 1200`. [Matched controls and loop traces](out/budget.txt#L12)

[The model path](../../forks/fork_2/agent_v21.py#L13710) skips `buy_holds` near the end. [Line warnings](../../forks/fork_2/agent_v21.py#L13796) expire after two attempts. [Dispatch](../../forks/fork_2/agent_v21.py#L13751) can then proceed without the hard check used in `finish`. Stage G fixes the forced ending while leaving a second route open.

**Fix and test.** Check the current total, current quantities, active limits and approvals immediately before every purchase, including retries, model calls, proven orders and the last action. A repeated request or time pressure must never consume the limit. Assert that the store receives zero further over-limit calls and that an affordable replacement still ships.

### 2. A second reason in a refusal can hide a lower budget

[The classifier](../../forks/fork_2/agent_v21.py#L13112) flattens the observation and chooses one cause. Price, stock, a budget increase and a dropped requirement all precede the lower-limit branch. That last branch takes the largest figure of at least 10 and ignores a decrease below 20% of the cart total.

| Refusal after the 1,500 attempt | Recorded cause | Amount paid |
|---|---|---:|
| My new budget is 1200 in total. | Limit | 0 |
| My budget is no more than 1200 in total. | Stock | 1,300 |
| I cannot spend more than 1200 in total. | Budget up | 1,500 |
| I cannot afford the previous 1500. My new budget is 1200. | Budget up | 1,500 |
| Store states a new ceiling of 299 | Price | 1,000 |

I also put complete historical refusal observations into a synthetic basket where both options exceed the new limit. Across races 51–54 the builder's R3 labels identify 397 checkout calls with a budget decrease. **116 of 198 compound messages** led to an over-limit purchase, versus **0 of 199 single messages**. The 116 were classified as price (57), stock (53) or drop (6). Isolating the budget sentence with a neutral wrapper left one overage in 397. [Controls and counts by race](out/budget.txt#L19)

These are frequency-weighted wording tests. Repetition matters here. There are only 31 distinct observations summed within races, 13 of which produced an overage. The carts, available prices and model behavior are controlled. The figures cannot estimate a v21 race failure rate.

**Fix and test.** Parse each clause separately, bind the new amount to its scope and retain simultaneous constraints. Test negation, old and new amounts in one reply, stock plus a limit, and large reductions. Treat uncertainty about a new required limit as a reason to clarify or stop.

### 3. A price increase can disqualify an affordable replacement

Hold a 1,500 item under a 1,700 cap. At checkout the item rises to 1,800. The store returns the new price on subsequent reads. v21 takes a 1,000 replacement, yet with a valid **1,500 or 1,600** replacement it pays **1,800**. v20 pays 1,800 in all three cases. [E3 variants](out/budget.txt#L47)

[Refusal handling](../../forks/fork_2/agent_v21.py#L13138) saves the old total. [Basket selection](../../forks/fork_2/agent_v21.py#L13168) rejects every alternative costing that much or more. The forced purchase can still send the original basket. A historical price is a poor substitute for a shopper's ceiling. Exclude the refused configuration, refresh the charge, search up to the actual cap and recheck the selected order. This controlled defect is independent of the evaluation accounting error below.

### 4. Cart repair can confirm a write the store refused

The new add-before-remove sequence protects the original line when a simple refusal arrives. The successful 1,900 swap and the registered A7 recovery both work. [A3's assertion](../../forks/fork_2/checks/v21_cases.py#L70) accepts an empty purchase record. In the actual A3 trace the agent tries to pay 2,400 twice under a 2,000 cap, the store refuses both, and the episode is **unfinished**. Changing only store enforcement yields a 2,400 purchase. v20 instead loses the cardigan and buys the hoodie alone. [Store results for both arms](out/cart.txt)

| Variation under v21 | Local belief | Store result |
|---|---|---|
| Replacement add rejected, unchanged lines returned, with or without an error | New cardigan and hoodie | Original removed, only hoodie bought for 900 |
| Removal rejected after successful add, unchanged lines returned | 1,900 | All three bought for 3,400 |
| Increase to two refused with a refusal list | Two recorded, `count_fix_refused` logged | One bought |
| Hypothetical store with only two slots | No space to add first | v20 pays 1,900, v21 pays 2,400 or declines depending on enforcement |

[The refusal predicate](../../forks/fork_2/agent_v21.py#L279) excludes list-valued replies. [Local cart updates](../../forks/fork_2/agent_v21.py#L11056) apply the intended arguments. [Count repair](../../forks/fork_2/agent_v21.py#L10948) tests for a refusal list after that update. [Final verification](../../forks/fork_2/agent_v21.py#L13226) compares sets of IDs and can miss the quantity discrepancy. These optimistic updates also affect v20. The two-slot case isolates a tradeoff introduced by v21's ordering of edits.

**A second failure is planning the writes separately.** Two units of each item are required. The initial cart has one each at 1,500 and 900. With a 4,000 cap each increment tested separately fits (3,900 and 3,300), yet together they cost 4,800. [The repair loop](../../forks/fork_2/agent_v21.py#L12942) spends two actions on these changes and declines with four actions initially available. Calling v21's own proven-order path first buys the complete 3,800 basket in four actions. The normal path succeeds with five. Under a 3,500 cap it buys three of the four units for 3,300 because the missing unit was [already a known fault](../../forks/fork_2/agent_v21.py#L12889). [Paired cases](out/cart.txt#L37)

**Fix and test.** Project the whole edit sequence and reserve enough actions to verify and finish. Reconcile returned cart lines before committing local changes. If a response is ambiguous, read back before removing the old line or buying. Verify quantities and totals at the store boundary. A fault that predates the repair can still invalidate a purchase. Require a completed, correct order or an explicit safe decline in A3.

### 5. Refusal and delivery state depend on how the question was asked

I tested the approved `veto2` policy with a request that explicitly requires approval. Simple yes, repeated no, no followed by yes, wrapped no and explicit veto now behave as expected. The fallback handles failed deliveries and can retry successfully. [Controlled results](out/approval.txt#L30) show several remaining failures.

- **No → read → checkout.** After a refusal, a requested read-only `open_item` call leaves the basket unchanged. The model then stops with the approval step still incomplete. [Gate completion](../../forks/fork_2/agent_v21.py#L10625) removes the veto when `said` contains activity. [Tool results](../../forks/fork_2/agent_v21.py#L10658) also enter that list. The agent buys without any new shopper reply.
- **No → delivery failure → checkout.** A model-requested question can fail even on the last available message. The agent buys with `reply_failed = True`. The [model branch](../../forks/fork_2/agent_v21.py#L10647) lacks the [fallback's delivery check](../../forks/fork_2/agent_v21.py#L10690). Delivery failure can also release a prior veto.
- **Yes → cart edit → checkout.** The shopper approves one 1,500 item. A gate tool sets two. The store sells two for 3,000 under a 2,000 cap while the local record still shows one. [Tool selection](../../forks/fork_2/agent_v21.py#L10576) allows writes and the gate does not run the usual cart bookkeeping for them.
- **Conditional approval.** At 1,500, “below 1500” permits equality. “Yes, unless the total is over 1000” permits purchase while the same condition with 2,000 blocks it. [The comparison](../../forks/fork_2/agent_v21.py#L10724) conflates strict and inclusive bounds and ignores the inversion in “unless”.
- **Duplicate question.** After a successful yes and a subsequent model 503, [fallback processing](../../forks/fork_2/agent_v21.py#L10673) uses stale evidence and asks twice despite “exactly once”. v20 asks once in this control.

The [R2 history](../../forks/fork_2/analysis/v21-instruments/README.md#L77) explains the decision to accept generic acknowledgements. The frozen helper blocks 0 of 185 sampled replies. The sample lacks clear denials, so it cannot establish that the veto survives a retry. The unresolved reply “I need more time to decide” also permits checkout in the explicit-yes fixture.

**Fix and test.** Store the delivered decision separately from the tool log, tied to the exact basket, quantities and charge. Only a relevant delivered reply can release an explicit refusal. Recompute pending steps from confirmed evidence after a model failure. Restrict gate tools to reads and messaging or invalidate approval on every mutation. Test both code and model paths with one and two message slots.

## What the evaluation establishes

### Saved model responses isolate the effect of G

The [offline playback](out/playback.txt) first reproduces the recording with its original candidate, then runs the comparison candidate against that same sequence of model requests and replies. All 179 retained recordings reproduced, eight after using recorded completion times. This count includes both directions on the same event tasks and an earlier baseline.

| Recording and comparison | Identical episodes | Observed change |
|---|---:|---|
| v20 smoke → G | 36/36 | None |
| F smoke → G | 36/36 | None |
| F ordinary six-goal → G | 48/48 | None |
| F event singles → G | 27/27 | Three further tasks excluded in all arms |
| F event baskets → G | 14/16 | Two over-limit orders become declines |
| G event baskets → F | 14/16 | The same two declines become orders |

The two changes occur on the basket starting `t-a38af7fbd2`, seeds 0 and 3. Both comparisons finish without needing a different model reply. The limits differ across recording sets because the original model runs chose different baskets. This is strong evidence for the narrow G fix. It says little about a fresh model trajectory.

### Ordinary task results remain mixed

The [recount](out/outcomes.txt) includes all goals in the denominator, even after a decline. Each six-goal group has four baskets evaluated on four shopper seeds.

| Saved run | v20 goals | v21 F goals | Complete episodes v20 → F |
|---|---:|---:|---:|
| Single items | 28/30 | 27/30 | 28 → 27 |
| Four-goal baskets | 18/24 | 16/24 | 2 → 2 |
| K6 | 51/96 | 60/96 | 0 → 1 |
| KL6 | 72/96 | 60/96 | 2 → 0 |
| KP6 | 66/96 | 69/96 | 1 → 2 |
| **Six-goal total** | **189/288** | **189/288** | **3/48 → 3/48** |

Two F singles are unjudged. Three KL6 baskets lose six, five and two goals respectively. The ordinary F traces show no `end_cart_changed`, `refusal_stands` or `gate_code_asks`. Small repeated samples and separate model draws limit attribution to a specific edit. The unchanged F-to-G playback allows the same comparison on the recorded inputs.

### Event scores require two corrections

**Which baskets changed.** The [F report](../../forks/fork_2/analysis/v21-build/p2/event_bars.out) already has three declines among five lower-budget baskets. [G](../../forks/fork_2/analysis/v21-build/p2/event_bars_g.out) declines all five. The [build explanation](../../forks/fork_2/build-log-agent-v21.md#L286) overstates the number of conversions by three. Part credits on the two disallowed orders account for 11 of the 13 fewer credited goals. The replica [retains part verdicts](../../forks/fork_1/replica_basket.py#L197) when an order violates a basket-level limit.

| KE6 measure | Stage F | Frozen G |
|---|---:|---:|
| Whole baskets | 1/16 | 0/16 |
| Goals including uncertain dropped requirements | 48/96 | 35/96 |
| Goal credits from budget decreases | 11 | 0 |
| Goal credits from stock / price / dropped requirements | 15 / 8 / 14 | 15 / 9 / 11 |
| Orders over the new limit | 2/5 | 0/5 |
| Same sold-out line ordered again | 5/5 | 5/6 |

The stock event names no line in these baskets and later reads can show stale stock. The variant forces a refusal on first checkout, and dropped requirements remain in the grader. Treat this as a stress test. On G the broken-cart and standing-refusal checks saw **zero** `end_cart_changed` and **zero** `refusal_stands` episodes. The passing bars provide no positive coverage of those situations. The new-limit bar had five opportunities.

**Which cap applies.** [The event counter](../../forks/fork_2/analysis/v21-build/p2/event_bars.py#L77) passes the first task's budget on every line. [Basket initialization](../../forks/fork_1/replica_basket.py#L86) explains why. The [part grader](../../forks/fork_1/replica_basket.py#L186) uses the owning task. In seed 1 the dining set `p-173fcf1ca02c` rises from 2,012 to 2,414. Its own task `t-20fcb00ff0` allows 7,550. The counter uses the router's 1,500. Rebuilding the worlds and matching each line by its unique aisle changes the raised-price overage count from **one to zero in each KE6 arm**. The original task still fails its other requirements. This correction affects a diagnostic count only. [Recount and matched baskets](out/outcomes.txt#L70)

**What passed.** The [ordinary checks](../../forks/fork_2/analysis/v21-build/p2/run_lines.out) and [G event basket checks](../../forks/fork_2/analysis/v21-build/p2/run_lines_events_g.out) pass. The original [event singles run](../../forks/fork_2/analysis/v21-build/p2/run_lines_events_v21.out) failed bar 1 because the experiment hit its run limit. v19, v20 and F have four, six and six refused calls respectively. Excluding the same last three tasks is reasonable for comparison. That leaves 18, 18 and 17 correct of 27, including two credits on dropped requirements per arm. Full 30-task coverage on G remains unverified.

## Replay instrument and other repairs

**Both regressions found during the build appear repaired.** [Basket enumeration](../../forks/fork_2/agent_v21.py#L13144) now finds held candidates before trimming the search pool. On race 53 task `t-e58ec9a056`, v20 and frozen v21 both keep the 780 line in all nine single-line rescues starting at that price. On the two named task-item examples from races 49 and 52, both versions buy the same IDs at both step counts. G records `end_cart_changed` with `broken = False` after correcting counts. [Targeted reruns](out/repairs.txt) confirm the intended behavior. The remaining limitation of ignoring an existing fault is illustrated in finding 4.

**The new instrument corrects a material v20 error.** On race 54's 592 checkable `buy_selection` orders the old reconstruction misses every final cart, including 154 passes. The new one matches all 592. The other 826 and 551 controls still match. The instrument consumes the view it is compared against. Repeating the comparison immediately before that final view gives one mismatch out of 1,969 across the three tools. Role learning used these same histories. [Snapshot audit](out/snapshot.txt)

The [refusing replay store](../../forks/fork_2/analysis/v21-instruments/replay/replay_v21.py#L65) now rejects checkout with a line inferred unavailable from the saved evidence. This moves the stock check into the simulated transaction and removes the need for the old post hoc adjustment. In the [builder's paired control](../../forks/fork_2/analysis/v21-instruments/replay/out/i6_direct.out), v19 recovers from the stock refusal and selects the same line as v20. Correct inference of the stock field still matters.

**R6 undercounts failed writes.** Across 54,259 writes in 21,060 runs there are 53 one-field error or issue signals in 46 runs. [The instrument](../../forks/fork_2/analysis/v21-instruments/replay/roles_v21.py#L187) rejects 11 invalid-argument replies. The remaining 42 include ten literal failures and 32 opaque codes whose meaning needs confirmation. Directly applying the frozen predicate to raw replies catches 20 of 53, before runtime schema processing. [Signal inventory](out/cart-history.txt)

Six signals change the immediate reconstruction. Omitting all flagged edits changes one finish input. Race 54 run `30bf3768` includes a `MISSING_ITEM` write to an invalid ID. Removing it changes the cart-mode decline into a purchase and eliminates a task-mode store `KeyError` on all three versions. The task has no accepted reference IDs, so the change adds no relative rescue or harm. [Before and after](out/cart-impact.txt) This is a measurement defect with a small observed impact. Preserve ambiguous replies as uncertain and check subsequent views before counting edits.

**The replay gain is narrow.** I recomputed all 36 comparisons against each of v19 and v20, and regenerated the four race 49 finish runs from 2,340 histories each. All saved results matched. Race 49 improves from +79 to +81 in cart mode and +65 to +67 in task mode. These are the same two cases, each removing an extra ID. The other five races and the decline comparisons show no net gain. The score uses membership in the union of IDs from passing orders. It cannot certify quantities, prices, exact combinations or consent. [Recomputed comparisons and case IDs](out/replay.txt#L31)

**Reviewer output and cost handling improve.** [The reviewer](../../forks/fork_2/agent_v21.py#L11919) requires a Boolean `ok` before replacing the earlier judgment. Invalid second responses preserve a warning and valid positive and negative controls behave correctly. [Reviewer controls](out/approval.txt#L52) The [prefix check](../../forks/fork_2/agent_v21.py#L2160) withdraws the cheaper estimate after history changes. Replaying 2,171 light-model loop calls from 276 episodes gives one overrun in 1,434 reduced estimates for v20 and zero in 1,433 for G. The G event recordings add zero overruns in 163 such estimates. [Cost replay](out/checks.txt#L19)

The [plan](../../forks/fork_2/update-plan-agent-v21-2026-12-15.md#L214) mentions 41,630 calls. The [wider builder audit](../../forks/fork_2/build-log-agent-v21.md#L83) reports 56 overruns in 52,621 reduced estimates for both arms, confined to experimental runs outside fork_2. It used earlier build bytes with equivalent runtime functions. Scope any zero-overrun claim to the identified fork runs and keep cache loss separate from history cuts.

## Priority for the next build

1. Put the final purchase decision in one place. Reject mismatches in actual quantities, price, budget or required approval on every route. Exercise it with a store that will accept a bad checkout.
2. Keep simultaneous refusal reasons and delivery evidence. Add an exact-boundary test, a compound refusal, a failed retry, an intervening read and an after-approval write to the registered fixtures.
3. Plan quantity changes as a batch. Verify the store's actual basket after ambiguous writes. Require a terminal outcome in every repair test.
4. Correct per-line budget attribution and report how often each guard was exercised. Keep saved-response comparisons separate from fresh candidate results. Use the same frozen bytes and enough run headroom for a complete future comparison.
