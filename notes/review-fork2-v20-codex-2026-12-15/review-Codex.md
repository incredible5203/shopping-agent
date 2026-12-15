# fork_2 v20 code review

15 December 2026 · Codex · [Frozen candidate](../../forks/fork_2/agent_v20.py) against [v19](../../forks/fork_2/agent_v19.py) · [Plan](../../forks/fork_2/update-plan-agent-v20-2026-12-15.md) · [Build record](../../forks/fork_2/build-log-agent-v20.md)

**Recommendation — hold promotion.** The new ending can submit a partial basket that its own failed repair created. It can also increase a quantity past a known total cap. The approval fallback can place an order while a refusal for that exact basket is still recorded. These failures have deterministic offline witnesses. Their frequency in a live race is unknown.

Keep the successful changes. A feasible cheaper basket can now be ordered before a store refusal. An empty second verdict no longer gives a light verdict heavy authority. The loop can afford more turns, and matched playback shows some of those turns finish a basket. The main open question is whether the final order is still valid after those turns or repairs.

**How much improved?** Six-item completions moved from 2/48 to 3/48 across separate runs. In [matched playback](out/reverse.txt), restoring v19's cost estimate alone removed all three extra item successes. All three came from one recurring task group. [The race 54 comparison](out/world54.txt) is unreliable because both stores that changed have demonstrable cart reconstruction errors.

## Findings in the frozen code

P1 findings block my recommendation to promote. P2 findings warrant follow-up. In the performance tables P1 and P2 refer to the builder's first and second paid evaluation phases.

### P1 · A failed replacement can turn a complete cart into a partial order

[Ending.finish, lines 12797–12822](../../forks/fork_2/agent_v20.py#L12797) computes `holding` and `whole` before `end_repaired`. [cart_basket, lines 13014–13036](../../forks/fork_2/agent_v20.py#L13014) can drop the old line and fail to add its replacement. A false result can then mean either “nothing changed” or “the cart changed and repair failed”. The caller reuses the earlier decision to buy.

With three actions left, the shopper wants a blue cardigan and a black hoodie under a 2,000 total cap. The cart holds 1,500 + 900. A fully read 1,000 cardigan fits. The store rejects adding it.

| Version | Store actions after setup | Outcome |
|---|---|---|
| v19 | Checkout 2,400 twice, then decline | No partial purchase |
| v20 | Drop the 1,500 line, fail to add the 1,000 line, checkout 900 | Hoodie alone |
| v20 control, replacement accepted with the same three actions | Drop 1,500, add 1,000, checkout 1,900 | Complete order |

[Paired traces](out/finish.jsonl) cover the frozen `turns → end_episode` path with a simulated spend stop. The store acknowledges the removal, so a failed second write cannot preserve the original cart.

**Repair.** Distinguish untouched, verified and partially changed carts. After a refused or ambiguous write, read back or reconcile the live quantities and recompute completeness, cost and approval for that cart. If the remaining actions cannot establish a valid order, stop the purchase. Exercise both operations failing separately and vary the remaining actions.

### P1 · The quantity repair can create an over-budget order and report a rejected edit as fixed

[Lines 12839–12859](../../forks/fork_2/agent_v20.py#L12839) increase quantity before checking the resulting price. With one 1,500 line held, two requested, an explicit total cap of 2,000 and no alternative, v19 buys one. v20 sets two, records `end_counts_fixed` and `end_faults`, then checks out **3,000** at a permissive store. Both outcomes miss the request. The additional 1,500 exposure is new. The plan's fallback for uncertain budget readings implicitly assumes an unchanged cart.

A second example has a 3,500 cap. The store refuses the change from one to two. [run_count_calls](../../forks/fork_2/agent_v20.py#L10872) appends the attempted write to `done` even on refusal. v20 records a fix and buys one. With two or three actions left, [the fixed reserve](../../forks/fork_2/agent_v20.py#L10861) also blocks a feasible set-and-buy sequence. Four actions work, and a direct `order_proven` control works in two without approval steps. [Results](out/finish.jsonl)

The [plan for A](../../forks/fork_2/update-plan-agent-v20-2026-12-15.md#L111) calls for `line_faults(False)`. The new `end_faults` drops [missing, duplicate, quantity and ownership checks](../../forks/fork_2/agent_v20.py#L11497). On identical fresh fixtures, both versions buy two different cardigans for a one-cardigan request, buy a hoodie for a cardigan request, or buy one of two units under a bulk cart schema. In each case `line_faults(False)` reports a fault, `end_faults` returns an empty list and the existing proven-order path can supply the right cart. These are inherited gaps in A's coverage. [Three controls](out/shape.jsonl)

**Repair.** Check the planned total before increasing quantities. Share the relevant structural checks across both checkout paths, distinguish attempted edits from verified quantities, and reserve actions for the actual tool schema and approval obligations. Preserve the plan's caution on uncertain budget readings while preventing new, known violations after a mutation.

### P1 · Asking the customer can still end in checkout after an explicit refusal

[The new branch](../../forks/fork_2/agent_v20.py#L10604) asks a question after two unresolved verdicts with no call. In v19 the same fixture skips the question. v20 correctly buys on a plain yes and declines on repeated plain no answers. [The other cases](out/approval.txt) expose two separate failure modes.

- **A recorded refusal can survive checkout.** Give the customer two messages. The first fallback receives “No, do not place the order.” On the next attempt the gate gives one unresolved verdict, then returns 503 errors. [The gate](../../forks/fork_2/agent_v20.py#L10560) checks an existing refusal only when another question is impossible. A single answer sets `answered`, so [the later model failure](../../forks/fork_2/agent_v20.py#L10646) can return permission. [finish](../../forks/fork_2/agent_v20.py#L12809) checks the refusal only on certain branches. The final state is `bought` with `refusal_stands=True` and `gate_ok=False`.
- **Absence of a recognized veto can become approval.** With “Only order if I say yes”, [code_gate](../../forks/fork_2/agent_v20.py#L10650) buys the 1,500 item after `{"reply":"No"}`, “I do not approve this order.”, a delivery error, or “Only if the total is below 1000.” A separate total notification can also exhaust the gate's check without a consent question. These weaknesses predate v20. C exposes them on the new fallback path.

There is also a v20-only message regression. In the `duplicate` case the shopper asks for exactly one approval, with a second check only if the price changes. The model cites proof of the first approval and leaves the conditional step unresolved. The price stays fixed. v19 asks once. v20 passes **all** steps to `code_gate`, repeats the proven question and consumes the last message.

**Repair.** Require affirmative evidence for explicit consent on the current basket. Treat delivery failures, unknown replies and unsatisfied conditions as unresolved. Retain refusals through retries and check them at every checkout. Pass only outstanding, applicable steps with their original metadata to the fallback. Test the final order and message count as well as question order.

### P1 · Removing the old rebuild loses feasible, fully evidenced orders

The [legacy finish test](../../forks/fork_2/checks/finish.py#L159) asks for black and supplies a hoodie whose record omits colour. I agree with the builder's decision to withhold that particular purchase. However, the replacement path also loses fully evidenced alternatives. [Matched cases](out/finish.jsonl) isolate two mechanisms.

| Setup | v19 | v20 | Cause |
|---|---|---|---|
| Two blue units, 1,200 **each**, holding 2 × 1,500, alternative 2 × 1,000, store ceiling 2,400 | Buys the 2,000 pair | Tries 3,000 twice and declines | [Candidate check](../../forks/fork_2/agent_v20.py#L12911) multiplies by quantity under `each`. [Price check](../../forks/fork_2/agent_v20.py#L11544) uses the unit price. With a 2,400 **total** cap v20 recovers. |
| Local cap 2,000, store refuses totals above 1,200, blue at 1,500 and 1,000 | Buys the 1,000 line | Sends 1,500 three times and declines | [Held-first selection](../../forks/fork_2/agent_v20.py#L12998) returns the same locally feasible basket before trying cheaper picks. The store's refusal supplies new evidence. |

The per-unit inconsistency predates v20. Removing [v19's rebuild](../../forks/fork_2/agent_v19.py#L12738) makes it decisive. Use one budget predicate across checks and construction. Remember a rejected basket with its refusal reason, and try a different proven combination after price refusal. Preserve the strict evidence requirement.

**A separate selection regression** occurs when two requirements overlap. The request asks for two blue cardigans plus one *different* cotton cardigan, total at most 3,150. Both versions retain two item entries. The distinctness instruction lives in the request, while the two parsed entries carry colour and material. With a 1,000 blue wool option and a 1,100 red cotton option, both versions buy 2 + 1 for 3,100. Change only the cheap blue material to cotton. v19 keeps both products. v20's second pass [sums quantities on the same ID](../../forks/fork_2/agent_v20.py#L13007) and buys three identical units. Carry item identity and explicit distinctness into joint selection. Test both permitted sharing and required separation. [Paired control](out/distinct.jsonl)

### P2 · A rewritten prompt can make F underestimate the next call

[call_guess](../../forks/fork_2/agent_v20.py#L2146) reuses the last prompt bill, adds nonnegative estimated growth at the highest observed light prompt rate, adds the largest loop completion cost and applies a 2.5 multiplier capped at v19's estimate. [note_usage](../../forks/fork_2/agent_v20.py#L2268) tracks the observed blended cost, including light calls outside the loop. [trim](../../forks/fork_2/agent_v20.py#L2367) rewrites earlier messages. A smaller prompt can require more cache writes. Growth becomes zero while the cheap prior bill survives.

**One recorded counterexample.** In `KL6-v20-s0`, basket starting `t-3254025544`, call 30 followed the sole P2 history cut. The estimate dropped to $0.0061401625, against $0.008596421 under v19. The billed cost was **$0.007260235**, 18.24% above v20's estimate. The remaining allowance was $0.009878426. Both versions could afford this call. No P2 episode crossed the ceiling. Peak spend was $0.046434165.

[Repricing every saved request](out/cost.txt) with both frozen versions separates the denominators behind [the build's figures](../../forks/fork_2/build-log-agent-v20.md#L187).

| Sample | Discounted light loops | Above estimate | Calls admitted by F on recorded prefixes | Episodes with an admission |
|---|---:|---:|---:|---:|
| P1 K6 and KP6 trial | 201 | 0 | 11 | 5 |
| P2 K6 and KP6 | 200 | 0 | 15 | 7 |
| P2 KL6 | 123 | 1 | 10 | 4 |
| P2 single and four-item smoke | 87 | 0 | 0 | 0 |
| **P2 total** | **410** | **1** | **25** | **11** |

The original trial passes in its registered scope. Extending [the existing F1 checker to KL6](out/kl6.txt) reproduces the failure. P2's eight operational checks still pass. With only $0.0065 left in a **counterfactual** replay, v20 admits this request, v19 refuses it, and v20 with `loop_paid` cleared refuses it. At the recorded price that would exceed the available amount by $0.000760235. This example does not establish a breach of the separate [last-call overshoot bound](../../AGENTS.md#L1616).

**Repair.** Invalidate the prior prompt discount when the reusable prefix changes. Keep sizing information for trimming and restore the discount after a new observation. Include the first call after every history rewrite in the cost check across all cells.

### P2 · Producer tracking is correct for empty objects, but malformed verdicts still suppress warnings

[ask and ask_models](../../forks/fork_2/agent_v20.py#L2298) clear and set the producer. [judged_check](../../forks/fork_2/agent_v20.py#L11844) retains the light producer when a heavy reply is `{}`. [check_cart](../../forks/fork_2/agent_v20.py#L11711) clears `judged_by` before each check and reads it immediately. This preserves existing callers and resolves the intended authority defect.

In a separate inherited case, `{"ok":null}` or `{"problems":[]}` is truthy and replaces a valid negative light verdict. The caller then discards the malformed result. The warning vanishes. No heavy privileges are granted. Validate the normalized decision before replacing a usable verdict and its producer together. [Empty, malformed and valid controls](out/approval.txt)

## What changed in measured behavior

### Build and regression checks

The reviewed freeze is `951324c9d`. I compared the 790,448-byte candidate to `agent.py` and `dist/agent.py`. All three SHA-256 digests are `5bd97c54a80a862161c51296d7e0b44e52c813ed8b14dcf699e03772a1986b37`. The [saved gate report](../../forks/fork_2/dist/gate-v20.json) records success. I ran local behavioral checks without rebuilding or submitting the candidate.

The [fresh suite comparison](out/suite.txt) matches the [builder's comparison](../../forks/fork_2/analysis/v20-build/out/suite_v19_v20.txt) exactly. Forty-seven of 50 outputs agree between versions. Three outputs differ.

| Check | v19 | v20 | Interpretation |
|---|---:|---:|---|
| `end_path_cases` | 7/12 | 12/12 | The narrow planned fixtures pass |
| `purchase_validation` | 1/7 | 2/7 | Corrects an excessive count, five expectations still fail |
| `finish` | 10/13 | 9/13 | The legacy hoodie lacks evidence of black |

Three checks crash on both arms. `review_v9_cases` expects `step_ask`, `step_wordings` expects `SHOW_STEP` and `twin_pair` expects `twin_pair`. Several others exit zero with unmet expectations. Restore or explicitly retire stale expectations and report crashes separately from unchanged results.

### Performance with the recorded shopper variants

I paired [the saved outcomes](out/paid.txt) by cell, seed, basket and task. Gains and losses count individual goals switching between correct and other labels. The six-item rows repeat the same four groups across four seeds in each shopper condition.

| Cell | Correct goals v19 → v20 | Gained / lost | Whole episodes v19 → v20 | Spend stops v19 → v20 |
|---|---:|---:|---:|---:|
| Single | 27 → 28 of 30 | 2 / 1 | 27 → 28 of 30 | 0 → 0 |
| Four items | 18 → 18 of 24 | 1 / 1 | 2 → 2 of 6 | 0 → 0 |
| K6, standard | 54 → 51 of 96 | 5 / 8 | 1 → 0 of 16 | 4 → 1 |
| KL6, lists answered | 61 → 72 of 96 | 15 / 4 | 0 → 2 of 16 | 3 → 3 |
| KP6, pairs sometimes refused | 66 → 66 of 96 | 6 / 6 | 1 → 1 of 16 | 3 → 2 |
| **Six-item total** | **181 → 189 of 288** | **26 / 18** | **2 → 3 of 48** | **10 → 6** |

The apparent six-item gain is concentrated. The basket starting `t-a38af7fbd2` contributes +12 of KL6's net +11. Across all three cells it contributes +11 of the net +8. The other three groups together lose three goals. Of the 99 goals without a correct label, 50 are `needs_not_found`, 21 `request_not_met`, 18 lost to declines, eight unjudged, one missing and one suboptimal. A new search or dialogue strategy needs evidence that it can learn and use more requirements. Additional turns alone leave most baskets incomplete.

**Coverage matters.** Across all 84 P2 traces, `end_counts_fixed`, `end_faults` and `gate_code_asks` each occur zero times. Five spend stops lead to forced purchases scoring 4, 4, 5, 4 and 5 out of six. One leads to a forced decline. A separate `proven_order` starts from a refusal call and scores 4/6. These traces give little direct evidence for A, B's second pass or C. The five forced purchases do not demonstrate that every line satisfied the full buy-path predicate.

### Isolating the extra turns

[Forward playback](out/cross.txt) of v19's run80 and run81 on v20 matches all 36 episodes. [Reverse playback](out/reverse.txt) starts from P2. I first required the original v20 to reproduce each episode. The harness's scaled clock changed a half-time reminder in two cases. Using recorded completion times for those two produced exact native requests and outcomes. Each v19 comparison used the same clock as its successful v20 control and stopped before any changed model request.

All 84 native episodes matched. In 73, v19 reproduced the same behavior. In 11, v19 first skipped a call on spend, consumed a shorter matching prefix and completed without needing a new answer. In three of those 11, v20 gained one goal. The other eight had the same goal count. All three gains came on the same underlying basket beginning `t-a38af7fbd2`. Two changed 5/6 into 6/6.

For a closer control I changed only `Runtime.call_guess` in a fresh v20 instance to v19's method for the 11 divergent episodes. In **all 11** this reproduced v19's consumed call count, environment calls and final part labels. The three extra goals depend on the new cost estimate in these recordings.

The +3 goals from the same recordings and the +8 goals comparing independent paid runs answer different questions. Model responses can vary across paid runs. The extra turns explain a specific, localized improvement. Evidence for a general race gain remains weak.

### Reliability of the replay and its checks

**The stock correction holds on the stored comparisons.** I scanned all 16,920 race 49–53 records, including records with equal outputs. The two versions differed on 0, 1, 12, 1 and 3 runs respectively. Exactly those 17 included a flagged line in at least one original outcome. All flagged lines had a final false value on the inferred stock field. I reran both versions on these 17 runs with both item definitions and both step settings. All 136 arm-level controls matched the saved outputs. A store wrapper then refused checkout for any of the flagged lines, left the cart in place and allowed recovery. The [results](out/replay.txt) agree with the symmetric scoring correction. All 20 net comparisons tie, including races 51 and 52 where the original price-only replay favored v19 by one. This is a sensitivity test on reconstructed states.

[The refined scorer](../../forks/fork_2/analysis/v20-build/judge_replays_corrected.py) only subtracts affected rescues among differing endings. It does not convert an originally passing, apparently accepted purchase into a harm when stock makes that purchase impossible. This omission had no effect on the stored comparisons above. Prefer an actual refusal and replay of both arms. Determine availability from the relevant stock field because [the default reader](../../forks/fork_2/agent_v20.py#L3118) can otherwise react to unrelated Boolean flips.

**The replay cannot certify A–D.** [The harness](../../forks/fork_2/analysis/e2-judge/replay/engine51.py#L276) supplies no budget, no process and no model. [finish_replay](../../forks/fork_2/analysis/v17-build/finish_replay.py#L42) infers quantities from the held cart or defaults to one. Its score compares product IDs against the union of accepted lines. It cannot verify requested counts, coherent combinations, price ceilings or consent. Its lower step setting is a constructed minimum. A no-regression result here can coexist with the paired failures above.

**The newer race inputs have independent reconstruction failures.** The [role check](../../forks/fork_2/analysis/v20-prep/roles_check.py) tests role availability and final tool classification. I checked the state that would actually be scored.

- **Race 53.** Of 2,678 placed orders, [final_buy](../../forks/fork_2/analysis/e2-judge/replay/engine51.py#L179) recognizes 1,816. All 862 `checkoutNow` observations use `is_accepted=True`, outside the success keys. Fourteen were passing purchases. Of the recognized checkouts, 76 have an empty reconstructed cart, including 17 passes. The ending can still run through a fallback call index. Its accepted-ID reference loses those purchases. [Counts by tool](out/cart-coverage.txt)
- **Race 54.** The new public harvest has 4,140 bodies. Terminal tool classification succeeds on 3,965/3,965 placed or declined episodes. However, [the role inference](../../forks/fork_2/analysis/e2-judge/replay/engine51.py#L81) treats `locate_listings` as a cart view and `open_page` as a cart edit. [Cart reconstruction](../../forks/fork_2/analysis/e2-judge/replay/engine51.py#L191) reads price `amount` as a quantity. Actual edits through `set_to_cart` and views through `my_items` lack roles.
- **Direct check.** I used only nonempty store cart snapshots after the last edit and before checkout whose price times quantity reconciled with the store's reported total. Under `buy_selection`, **592/592** reconstructed carts disagree with those snapshots, including all 154 passing examples. In 586 cases even the IDs differ. Controls give 0/826 mismatches under `CheckoutItem` and 0/551 under `orderBuy` where a valid snapshot exists. [Snapshot results](out/snapshot54.txt)
- **Task sections.** [needs.py](../../forks/fork_2/analysis/e2-judge/replay/needs.py#L95) runs before the learned roles are available in that process. It locates 0/655 and 0/776 passing checkouts on races 53 and 54, respectively, and falls back to all observed sections. Browsing an unrelated section can add a spurious requirement. [Coverage](out/needs-coverage.txt)

**Race 54 should remain unscored for promotion.** The [unchanged runner](out/race54.txt) gives the same numbers at both step settings. The 1,424 refusal paths tie. No replayed order becomes a decline. The net measure is rescues minus harms, independent of how many original episodes passed.

| Ending input | Raw net v19 → v20 | Raw delta | Delta applying the builder's rescue-only correction | Delta also counting accepted but unavailable orders on passes as harms |
|---|---:|---:|---:|---:|
| Cart items | +87 → +95 | +8 | +9 | +24 |
| Task sections | −30 → −32 | −2 | −2 | +9 |

These are diagnostics of the measurement error. In [the store breakdown](out/world54.txt), `buy_selection` alone contributes +14 raw cart net. Of the 18 changed `orderBuy` runs, 16 omit a successful last addition from the reconstructed cart. Those include all ten new harms in that store under cart items and all eight new harms under task sections. The third store has no changed endings. The published correction applied to these records would miss the task-section threshold in both settings. A symmetric correction reverses that result by penalizing stale lines on passing runs. Neither interpretation repairs the underlying cart history. Reconstruct the observed carts first and keep the scoring rule fixed before rerunning.

**Retry instrumentation.** [Bar 8](../../forks/fork_2/analysis/v20-prep/run_lines.py#L91) uses adjacency to detect an immediate retry. F can insert `loop_guess` before the next refused pair. All six original P2 traces contain one refusal pair and pass legitimately. Injecting an immediate repeat of each refusal in memory causes the check to catch just one of six. Ignoring only `loop_guess` catches all six. Compare request events by identity or skip estimator metadata. [Injection results](out/paid.txt)

## Next decision

1. Block partial or over-cap orders created by repair. Verify live quantities and require fresh, positive approval when requested. Preserve valid purchases on accepted writes.
2. Recover cheaper proven baskets after rejection. Unify per-unit semantics and preserve required product identity. Keep the unproven hoodie out.
3. Invalidate stale discounts and test the complete range of shopper variants. Retain the additional turns where the cost assumptions hold.
4. Validate per-store tools, terminal success flags and snapshots before interpreting race deltas. Rebuild accepted IDs and task sections with the same parser. Then measure whole-basket outcomes on additional independent task groups, including cases with unmet requirements and mandatory approval.

All work was offline. The frozen agent, build records, original checks and replay engine were left unchanged. [Reproduction instructions](reproduce-Codex.md) list the local inputs, scripts and controls.
