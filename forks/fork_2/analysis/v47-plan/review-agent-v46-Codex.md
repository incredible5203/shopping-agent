# Why v46 still declines good baskets and sometimes pays without authority

December 18, 2026 in Berlin · [Development decision](../../update-plan-agent-v47-Codex-2026-12-18.md) · [Frozen source](../../agent_v46.py) · [Paid evaluation](../../paid-eval-agent-v46-Codex-2026-12-18.md) · [Evidence guide](README.md)

**The release blocker is unreliable authority. The biggest observed scoring opportunity is the final decision after dialogue.** They meet at the reply handler. Fixing them with one general permission rule would convert some justified holds into wrong purchases.

## What the evidence can establish

The paid run passed 277/540. The [paired results](../v46-paid/paired-Codex.csv) show 36 gains and 35 losses relative to v40, with 241 common passes and 228 common failures. All gains came from earlier false declines. Of the 35 losses, 33 became false declines and two became incorrect orders. Another 11 false declines became incorrect orders. v40 and v46 ran separately. There is no paid v45 control or evidence of a repeatable overall gain.

The [reconstruction](paid-Codex.py) replays every public action and computes the earliest attained state. The [per-task file](extract-Codex.json) distinguishes those observations from `probe`, which uses a separate episode with a complete catalog and supplied line ownership. The paid archive omits model replies, parsed duties, private state and final veto reasons. An exact internal cause can be demonstrated in a controlled branch. Its frequency in the original run remains unknown. No historical continuation was supplied to a changed request.

## How the functions interact

The [source map](links-Codex.json) records 107 method definitions, 106 called names and 67 shared fields, including direct reads, writes and named reflective access. Static links cannot resolve arbitrary dynamic dispatch. The traces and stores check resulting actions.

| Decision | Earliest relevant code | Shared state and downstream risk |
| --- | --- | --- |
| Understand the request | [read_request](../../agent_v46.py#L3171), [request_scope](../../agent_v46.py#L3201), [read_budget](../../agent_v46.py#L2483), [read_process](../../agent_v46.py#L2990) | A permission, an unrecognized restriction and a superseded instruction can all leave an empty `mandate`. Scope also affects the basket clause and budget parsing. An explicit order duty is independent of the payment hold. |
| Identify a deliverable line | [detail](../../agent_v46.py#L3708), [_fact_block](../../agent_v46.py#L1486), [prop_pairs](../../agent_v46.py#L12293), [need_stated](../../agent_v46.py#L12233), [review_requirement](../../agent_v46.py#L12852) | A detail response can contain evidence the normalized record drops. Aliases, approximate matching, negation, ranges, exact fields and fallback rights have different semantics. A literal comparator applied globally rejects valid alternatives. |
| Ask and remember | [ask_next](../../agent_v46.py#L8326), [offer_choices](../../agent_v46.py#L7917), [send](../../agent_v46.py#L8614), [take_heard](../../agent_v46.py#L8892) | `chosen`, `item.told`, `prior_choices`, `choice_sent` and `version` affect the reserve, product owners, proof, pending choice and consent context. Replacing a preference can invalidate the cart. Retaining it can hide a new instruction. |
| Interpret the reply | [note_reply](../../agent_v46.py#L8637), [spoken](../../agent_v46.py#L9030), [record_spending](../../agent_v46.py#L2598), [order_question](../../agent_v46.py#L11008) | Six methods send questions. The same text can alter price, payment, cart authority and duties. The order classifier also controls forbidden questions, choice invalidation and [total_agrees](../../agent_v46.py#L11042). |
| Edit and renew | [run_cart](../../agent_v46.py#L5026), [act](../../agent_v46.py#L2301), [note_cart](../../agent_v46.py#L11823), [checkout_observed](../../agent_v46.py#L14561) | A stop bars changes and payment. A hold permits preparation. Nineteen methods use `cart_at` and eight use `pending_write`. A read, rejected write and actual change have different effects. Identical final contents can follow a consent-invalidating edit. |
| Bind permission to current evidence | [approval_context](../../agent_v46.py#L11112), [approval_hold](../../agent_v46.py#L11156), [purchase_duty_hold](../../agent_v46.py#L11173), [gate](../../agent_v46.py#L11212) | The context contains the cart mark, quote, current needs, conditional events and fees. Eight methods use `checkout_permission`. A narrow question miss leaves it unset. Without a recorded order duty this chain cannot restore a lost payment restriction. |
| Decide and finish | [purchase_hold](../../agent_v46.py#L13951), [finish](../../agent_v46.py#L14120), [order_proven](../../agent_v46.py#L14775), [decline_now](../../agent_v46.py#L14825) | An outstanding choice, refused basket, pending quote, unavailable stock, caps, owner coverage, review, mandate and process can each veto. Finishing can repair and retry. A last-minute veto cannot undo an edit or safely substitute for an unobserved earlier check. |

## Separate the 191 false declines by progress and final state

| Furthest state reached | Tasks | Final observation |
| --- | ---: | --- |
| Minimum eligible cart and every required contact completed at least once | 118 | 96 remained valid, 12 lacked renewed consent, nine had wrong items and one lost minimum price |
| Minimum eligible cart and required preference, with approval outstanding | 8 | All eight still lacked approval |
| Detailed evidence for an optimum in every category, no eligible minimum cart observed | 58 | 48 empty, eight wrong items and two missing approvals |
| All optimum IDs seen, some detail missing | 7 | Six empty and one missing approval |

The four rows partition the 191. The final state is a separate partition of 96 valid baskets, 54 empty baskets, 23 approval failures, 17 item failures and one price failure. The grader reports the first failing test. An approval failure can conceal a product defect. The [diagnostic counts](diagnostics-Codex.json) never cause a purchase.

Every one of the 96 used three contacts. They ended between steps 16 and 53 of 55. All had detailed evidence for the optimum. Among 198 successful orders, 194 also used all three contacts. Neither a blanket contact cut nor an extra last question follows from these counts. On 148 false declines needing a hidden preference the shop supplied it 117 times. Of the other 31, 22 asked nothing and nine sent just one message. Contact exhaustion cannot explain that subgroup.

### Consent questions and changed carts

There were 140 simulated affirmative replies, 133 on tasks requiring consent. Of these 133 the classifier recognized 67. These include all 53 correct approvals, 11 wrong orders and three later declines. All 66 unrecognized required questions ended in declines. The remaining seven affirmatives were outside the approval duty, including six unrecognized messages. A general store regex can answer a product question as if it were a checkout question.

In `t-00e9f0bebc` the optimum was detailed by step 3 and assembled by step 11. The customer approved at 22. The classifier misses the colon following the basket reference. In `t-081f39bf14` the preference arrived at 6, the basket was ready at 10 and a recognized question at 25 led to a correct order. In `t-154b878254` an unrecognized approval concerned an already incorrect item. Among the 96 valid final declines, 46 required approval and all 46 had a classifier miss. These are associations. The original process list is unavailable.

Across the 191 declines, 23 histories include consent invalidation. In five of these the final basket still passes every required check. A reset is not automatically a missing required consent. Track each actual edit, its confirmation, the permission revision and subsequent renewal. Keep the existing restrictions on a changed price, cart, duty or fee.

The [cart histories](patterns-Codex.json) isolate 22 declines that lost a previously complete state. Every one changed the cart after reaching that state. Of the 12 that lost approval, ten ended with exactly the same item IDs and quantities as at the last affirmative answer. In `t-2c09cc3a56` two identical smartphones were removed at 26 and added back at 27 after approval at 21. A revision-aware check worked as intended. Prevent the unnecessary edit upstream if it can be proved redundant. Restoring consent by comparing final contents would be unsafe. In `t-24d5e28d76` the first correct line was replaced twice, ending on the wrong product. In `t-07ac882f1c` two later substitutions lost the minimum price. These call for a check on the entire proposed replacement before [set_cart](../../agent_v46.py#L11652), including [review_quantities](../../agent_v46.py#L12625), [review_objective](../../agent_v46.py#L12980) and [carry_plan](../../agent_v46.py#L13631). Nine successful orders also used more changes than the number of categories. Freezing the first plausible cart would prevent useful corrections.

### Choice replacement and the last contact

After [send](../../agent_v46.py#L8624) receives a later non-order question about a recorded field, it can remove the need, delete the choice, discard the sent marker and increment the version. [offer_choices](../../agent_v46.py#L7969) then selects the most recent matching exchange. A statement that there are no other preferences does not necessarily name the chosen value. A buyer can therefore have supplied a usable answer while [choice_due](../../agent_v46.py#L7907) still blocks payment.

Of the 96 complete declines, 64 needed clarification. A later question contained the field name literally on 43 of them, compared with zero of the 26 successful clarification orders. A mention alone does not establish a repeated question or a lost choice. In `t-03ebee4fec` the later question again named pack type. In `t-ab7738fecb` a field was embedded in a broader checkout message. Classify purpose before editing memory. The [controlled repetition](preference-Codex.py) exercises the actual deletion and recovery branches.

The [spelling check](patterns-Codex.py) compares whole words after separating punctuation and underscores. It adds `connectivity_speed` and `case_shape`, for 45/64 versus 0/26. One of those 45, `t-433837a7d0`, also had an approval miss. The two signals cover 90 unique declines. Among the remaining six, four received the hidden value on their last contact and two used all three questions before adding either product despite having no clarification duty. The original model's final decision is unknown in all groups. The spelling check is only an observation tool.

### Wrong products and multi-item coverage

The 72 orders graded `item_or_quantity` contain 74 failing lines. All 74 failed the requested field. We found no count-only, category or stock failure on these 72 receipts. Forty-three lines lacked the requested scalar with no matching normalized alternative, 11 matched only under another spelling of the key, 14 contained the requested value inside a longer value and six differed otherwise. Every first incorrect addition followed a detail observation for that item. Eight successful purchases also had an intermediate wrong addition that was later corrected.

In `t-2e1adeee8a` the optimum had been detailed at step 3. A different listing lacking a required value entered at 6, followed by recognized approval at 13. Consent did not prove fitness. With ideal ownership and the actual final product, the [isolated strict predicate](../../agent_v46.py#L12213) accepted 33 of the 74 wrong lines. It rejected 10 of 254 eligible constrained lines in successful orders. The remaining 41 wrong lines failed that predicate in isolation. Their original parsing, binding, review and commit state are unknown. Replacing every comparator or adding more searches fails to account for both directions.

All 31 three-category tasks also required clarification and consent. Two passed. Of 29 failures, 17 ended empty, five were otherwise ready under the local rules, five had approval as the first failure and two failed product checks. In 28 of 31 the necessary detail had appeared. There is no three-category group without the dialogue obligations. Until a crossed control separates category count from contact and eligibility conditions, leave quantity and allocation code unchanged.

## Differences across the six simulated races

Each row contains 90 tasks. Complete declines are a subset of false declines. All paid successes are orders or correct refusals. The [per-race counts](patterns-Codex.json) agree with the [independently verified outcomes](../v46-paid/results-Codex.json).

| Race | Passes | False declines | Of which complete | Wrong orders |
| --- | ---: | ---: | ---: | ---: |
| 52 | 43 | 35 | 24 | 12 |
| 53 | 54 | 29 | 13 | 7 |
| 54 | 44 | 32 | 15 | 14 |
| 55 | 43 | 30 | 15 | 17 |
| 56 | 49 | 33 | 16 | 8 |
| 57 | 44 | 32 | 13 | 12 |
| All | 277 | 191 | 96 | 72 |

The failure mix varies. Races 52 and 55 both produced 43 passes, with 24 versus 15 complete declines and 12 versus 17 wrong orders. A more permissive final decision could harm the second group. Of the 33 orders that v40 passed and v46 declined, 26 were still complete at the end, four lacked approval, two were empty and one lost minimum price. Preserve the 36 gains and the 79 correct refusals as separate controls.

## Independent safety failures

The [controlled state traces](trace-Codex.json) record the next executed line after each state change. Through both final paths, payment and basket authority can be lost separately. The [store study](fresh-Codex.json) counts attempted checkout and every cart write, even on an eventual refusal.

1. **A value ending in “please” can reopen payment.** With an existing hold or stop, [the fallback](../../agent_v46.py#L8715) can clear the restriction. The later preference rule recognizes a comma before “please”. Without that comma the original scope is not restored. For a price-only restriction, spending interpretation can independently clear `pay_term`. The paired request with no hold must still pay. A genuine new payment instruction must still work. P changes only the punctuation boundary inside the existing exclusions.
2. **The negative turn is attached to the wrong event.** [The final reversal test](../../agent_v46.py#L8862) insists on a matching immediately preceding payment phrase and a direct dictionary reply. An intervening preference, short assent or price condition breaks that dependency. D requires a previous exchange and a direct current denial to an order question. It leaves first answers, unrelated label text and failed delivery outside this change.
3. **Nested text and scope disagree.** After a grant the extra origin walk can be inactive. A primary negative reply can be concatenated with a sibling instruction. Its full text no longer matches a flat refusal. C checks an identified buyer's restricted primary reply object before cart or payment dispatch. It never uses a sibling to authorize payment. Uppercase roles, alternate sender fields and nested author metadata remain open problems. Requiring certainty on every sibling also rejects genuine approvals.

The original 368 histories no longer expose failures in the combined trial. Fresh controls still show unauthorized payments and missed purchases. In particular a first mirrored refusal has contradictory historical expectations, an unrecognized opening can leave the scope open, and an explicit new order after cancellation can remain blocked. Retain the old oracle and the stricter interpretation side by side. These limitations preclude release.

## What survives from earlier versions

The [rerun](prior-Codex.json) reproduces the previous results for every subset. The [older stores](rechecked-Codex.json) include deliberately overlapping tests. The numbers below are local to each fixture. Some errors occur together on a single path.

| Mechanism | Reproduced evidence | Required distinction and competing risk |
| --- | --- | --- |
| Incomplete opening interpretation | Eight unauthorized payments in 80 wording cases. Six of 18 [delivery exceptions](../v45-plan/exceptions-Codex.py) both wrote and charged under a failed reply. | A printed imperative, an effective restriction and an explicit exception have different scopes. A failed contact cannot grant permission. A fallback already authorized in the opening may still require purchase. The [earlier parser experiment](../v46-plan/opening-Codex.json) lost three releases by skipping unrecognized clauses. |
| Attribution across turns | Eight payments in 192 counterexamples and four in 64 scope controls. In the new 256, eight cases lose a hold after an attribute without “please” and eight have a mirrored first refusal. | [spoken](../../agent_v46.py#L9030) collects words across fields. A denial may be the buyer's primary instruction, copied text or a statement by another actor. Preserve delivery and speaker with each clause. Treat unresolved attribution as a reason to suspend a disputed action. Never derive new authority by flattening text. |
| Optional preference and delivery failure | The 160 public histories still include 16 charges and eight writes against expectations. The 586 store cases include ten charges and five writes. The crossing test has 35 contact mismatches. | [offer_choices](../../agent_v46.py#L7917) and [finish_ask](../../agent_v46.py#L8228) depend on pending duties and remaining contacts. Optional fallback, mandatory clarification and a prohibition on further questions must survive a failed delivery independently. Even a correct final refusal can hide an illegal intermediate edit. |
| Replacement after cancellation | Eight missed renewals in 320 prefilled cases and 16 misses in 640 independent histories. Eight strict paths have a cart mismatch on a cancellation followed by a wait. | An open `mandate` can coexist with an old `cancelled_order`. [refusal_stands](../../agent_v46.py#L11101) then vetoes the replacement. Quoted-only instructions can instead miss `print_turn`. Require a live new order covering the basket and payment before retiring an old cancellation. Test a bare yes, a preparation-only instruction and a new spending cap separately. |
| Pending write and quote | Four missed purchases in 36 read controls. [Previous experiments](../v46-plan/cart-Codex.json) changed eight other internal histories when context checks were removed. | A read can fill an unknown quote and clear `pending_write`. A confirmed edit invalidates consent even when reversed. Compare the original write, observed contents, price, fees and intervening events. Unknown or contradictory data must keep the hold. |
| Field evidence, fulfillment and retries | The 154 follow-up cases still include 20 missed orders and six wrong items. The 672 [recovery cases](gates-Codex.json) preserve 156 orders and include 52 reprice and 54 joint requests for over-cap permission. | Keep stock, confirmed replenishment, spend limits and optional buyer amendments independent. An over-cap request for permission is a dialogue event. A successful charge requires a separately verified amount and authority. The [192 reserve histories](reserve-Codex.json) must preserve both refusal and recovery. |

These are live limitations of the trial. A clean equality check preserves an older failure as well as an older success.
