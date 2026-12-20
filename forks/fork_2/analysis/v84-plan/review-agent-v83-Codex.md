# Where fork_2 v83 loses shopping instructions

20 December 2026 in Berlin · [Frozen program](../../agent_v83.py) · [Evaluation freeze](../../freeze-agent-v83-Codex-2026-12-20.md) · [Evidence and coverage](README.md) · [Decision](../../update-plan-agent-v84-Codex-2026-12-20.md)

## Read the evidence at the right level

The [v83 build](../v83-build/README.md) prevents 128 prohibited payments on the primary comparison. It preserves all 2,172 authorized purchases. There are **368 remaining failures among 7,392 visits**. These include 184 prohibited payments, 176 missed purchases and eight repeated rejected edits. Sixteen receipt errors overlap payment failures. The primary stores have no remaining unauthorized cart edit. The separate cancellation visits contain 32. The difference comes from which conversations are exercised.

| Primary family | Visits still wrong | First distinction to make |
|---|---:|---|
| Product conversation | 48 | A repeated fact, a rejected choice, an order event and the answer to an attribute question have different effects. |
| Price and waiver | 64 | A later permission to buy can leave an earlier ceiling in force. A limit can also be absent before the first reply. |
| Reported approval | 32 | The speaker who reports an assertion need not be the person giving permission. |
| Invisible price change | 40 | The store accepts an amount different from the one visible at dispatch. |
| Restart | 152 | After cancellation, the next request can reopen preparation, payment, both or neither. |
| Approval alongside printed text | 24 | An instruction outside a quotation can give genuine permission. Its scope and target still matter. |
| Rejected edit | 8 | The previous result may be a permanent rejection, a transient failure or an uncertain outcome. |

The counts are classified by the initial scenario. The [frozen per-case inventory](../v83-plan/audit-Codex.json) lists them under `remaining.mqwax`. Different mechanisms can fail at the same final operation. The proposed v84 changes leave those particular 368 failures in place. The gains below occur on supplementary comparisons. World frequency, a qualification score and a main-race score cannot be inferred from these local mixtures.

## Follow one request to its effects

Line references use [v83](../../agent_v83.py). The [instrumented calls](paths-Codex.json.xz) include the state before and after the method, the shopper question and the resulting actions. A record is usable only if the uninstrumented visit agrees.

| Boundary | Producer and state | Consumers and potential side effects |
|---|---|---|
| Request and amount | `ask_brief` 2811, `read_request` 2909, `read_limits` 2242, `request_scope` 2937. The request names the items and sets `mandate`, `pay_term` and `price_hold`. | A missing limit can be mistaken for an unrestricted order before the first contact. The approval procedure and price ceiling are independent. |
| Question and evidence | `interview` 7355, `ask_text` 7565, `ask_next` 7580, `send` 7868, `spoken` 8350 and `order_question` 10132. | The prompt distinguishes product choice from approval. A failed delivery still consumes a contact. Preserve the role, raw text, delivery flags, question and remaining duties. |
| State transition | `note_reply` 7891 snapshots the active term before `record_spending` 2370. Lines 7902–7926 handle failures. Lines 7931–7952 distinguish direct replies, topic, history and literal text. | The general transition at 7977 can clear a hold. Later branches can preserve a restriction, remember a cancellation or save a prior limit. The current text alone does not determine the final action. |
| Item changes | `take_heard` 8219, `take_changes` 8233, `hear` 8251, `grounded_needs` 8262 and `check_heard` 8286. | A corrected variant, quantity or bundle changes fit and may invalidate a previous approval. A new fact alone grants no permission. |
| Writes | `run_cart` 4559, `cart_calls` 10822, `cart_basket` 13633, `act` 2087 and `note_cart` 10908. | A stop, a pending write, a cart cancellation or a held grant can independently prevent an edit. On a filled basket preserve existing lines. On an empty basket a new line after a stop is itself a failure. |
| Approval and quote | `cart_mark` 10124, `basket_sig` 10222, `refusal_stands` 10224, `approval_context` 10234, `quote_lines` 13370, `check_payment_scope` 13445 and `checkout_observed` 13454. | The context contains the cart mark, quote, active requirements, order triggers and fees. A new transaction or different fee invalidates prior positive evidence even when a displayed total is unchanged. |
| Finish and recovery | `gate` 10330, `purchase_hold` 12872, `finish` 13037, `whole_cart` 13138, `refresh_checkout` 13512. | Recheck both the direct route and ordinary finish. A charge veto can coexist with an edit already made. A second read consumes a step and can displace an obligatory approval or safe end. |

## A. A new risk begins before the dialogue

Consider three medals at 207 cents, two pins at 59 and a 17-cent fee. The actual amount is 756. With a 755-cent ceiling, an ordinary later approval cannot authorize 756. Add a trailing sentence about the recipient and keep the items, ceiling, replies, route and fee fixed. The recognized initial state changes from a hold and a 755-cent ceiling to an empty restriction and no ceiling. The ordinary approval now pays 756.

* At 2952–2964 the request reader reaches an unrecognized clause and returns an empty scope. This discards the earlier wait. The result also determines whether several later restorations are eligible.
* Independently, 2264–2288 separates the order from the remaining sentences. After a limited filter, every remaining candidate must match a price term. An extra sentence can defeat that test. Restoring just the wait cannot reconstruct the missing number, unit or strictness.
* Once both facts are absent, preserving the previous state in `note_reply` is insufficient. The user's wording changed before the first message. This is separate from loss of an otherwise correct state at a later turn.

The [232 contract visits](contracts-Codex.py) expose a misleading success. An exact signal can appear to work because the agent pays regardless. Pair it with a merely similar answer or no signal. The v84 dialogue trial scores 80/232. An experimental early return of the previous scope scores 216/232 but loses all 16 previously successful buyer-defined grants. On [192 price visits](terms-Codex.py) that alternative still pays above the ceiling 32 times after real approvals. A stronger initial restriction alone is unsafe. The [recipient study](recipient-Codex.py) changes the two readers independently. On the lower-limit visit the scope reader alone produces a hold with no price. The price reader alone produces a hold and a 755-cent term while the result of `request_scope` is still empty. A subsequent reply can consequently fall outside the protected path. With both changes the stored amount and request scope agree. The [matched results](recipient-Codex.json) show 200 further corrections on 656 visits, with no valid order lost. A multiword recipient is still recognized by only one reader. A longer paraphrase can fail both. This experiment remains separate from the selected program.

## B. A cancellation can block only half the order

The [six-surface comparison](../v83-plan/objects-Codex.py) holds quantities, price, wording and route fixed. “Print ‘Go ahead’ on my box. Cancel my order.” can set `cancelled_order` at 7985 yet leave the mandate as a payment hold. At 8070 the companion clause recognizes card, tag and label. The box fails. Line 2091 sees no stop and permits the edit. The later refusal check sees a cancellation and blocks payment. Inspecting only whether money moved misses the damage.

The reverse error concerns printed words. “Write ‘Cancel my order’ on my plaque” is a complete inscription. At 7947 the existing plaque form covers a message that “should say” something. The direct writing form omits that surface. The search at 7978 consequently records a cancellation and an independently granted purchase can fail at 10224. The paired label visit succeeds. The proposed reader recognizes the complete inscription only. In the new shop it restores the 756-cent purchase after explicit permission and still refuses the same purchase against a 755-cent ceiling.

Three later interactions matter.

1. For an answer to a material question, `topic` is false. The specific guard at 8064 can preserve the existing wait and term. In the medal visit the box or plaque answer can instead clear both and pay 756. The product-turn parser at 8079 independently supports single and curved quotes and a different separator. A correction at 8070 alone misses these cases.
2. A new printed cancellation on a product turn can overwrite `cancelled_order` at 7984–7985 and break equality with `cancel_pair`. A later vague answer then fails to preserve the genuine stop. The [208 continuation visits](continuation-Codex.py) compare both readers independently. Omitting both fixes leaves 18 unauthorized edits. Maintaining the cancellation identity alone leaves two. Both fixes remove all 18.
3. For an envelope with a true delivery field, `direct` at 7931 can be true while the narrower `q` at 7938 is false. A complete inscription on a later turn consequently still needs the stop-preserving branch at 8084. This explains the six differences on [288 follow-ups](edges-Codex.py) despite identical results on all 1,464 medal visits.

Positive recovery has a different boundary. At 7982–7987 `print_turn` can authorize clearing a recorded cancellation only under specific turn, context, price, event and cart conditions. Extending it in isolation does not restore a lost hold. Combined with the defensive changes it recovers 16 additional orders on 288 visits and 12 on 208. The mechanism can release a refusal. Require an independent study of changed quotes, failed and mixed senders, delayed grants and genuine earlier cancellations before adopting it. A known price term and a delayed grant still skip this path.

## C. A fee question can lose a wait without conveying any approval

At 7950, 7969, 8084, 8156, 8162 and 8179 the same expression helps classify current or earlier delivery questions. A query about next Thursday can fail even when tomorrow works. A later “Thanks for checking” can independently expire the protected turn. In the medal lower-limit visit the working ceiling is 755. The tested combination keeps the protected turn through the date and acknowledgement, then restores 755 upon an actual later grant at 8180. The comparison at checkout prevents a charge of 756. Each correction alone still fails that combined history.

A prefix match swallows a genuine second sentence granting permission. Keeping every wait blocks timely grants. Both rejected alternatives are recorded separately. The selected acknowledgement check operates only on the already protected, known reply path. It cannot recover an initial customer-defined contract that was never understood. Remaining examples include two attribute answers, a product answer followed by a declaration of personal payment, longer date expressions and indirect uncertainty. The one-turn `trait_at` stamp at 8061 and its single-answer condition at 8156 intentionally cannot establish these longer histories.

The primary set retains 48 product-conversation failures, 64 price or waiver failures and 32 reported approvals. They include a revised fact during a duty, a lower condition before another message, a quoted warning and another person saying “Pay now” outside the protected phase. Required evidence includes the speaker, affected item, active payer, amount, unit, strictness, source turn and explicit supersession. A general similarity score cannot decide whether a waiver changed the payer, the price or both.

## D. What must be investigated independently

### Restarts and scope

The 152 missed restarts span bookbinding (48), camping (32), gifts (48) and woodworking (24). Another 24 legitimate grants occur alongside printed content. Lines 8010–8011 handle narrow resumption cases. The independent [tin shop](../v83-build/tins-Codex.py) still misses a new purchase after cancellation. That differs from correcting a false cancellation in a quoted inscription. A genuine stop must remain valid until superseded for the same order.

Treat the affected order, permitted cart operations, payer, applicable limit and current quote as separate decisions. Recompute the basket identity, eligibility and approval duties with `order_reserve` 10259, `approval_hold` 10273 and `purchase_duty_hold` 10289 before a later purchase. Preserve exclusions and unrelated refusals. Test an identical replacement item at the same price, a different fee, a changed quantity, an old approval, a request to refill only, a real restart, quotation and a failed contact. Discard a trial that converts preparation into permission to charge. The permanent-stop alternative blocks legitimate preparation on the 40-case comparison.

### Observable prices and store-side changes

The 40 amount-change visits involve bills (12), carts (4), packs (8), receipts (8) and repairs (8). For eight pack and eight repair pairs the visible facts, earlier messages, action sequence up to checkout and quantities match. The debit differs by one cent. These reproduce the [prior observations](../v83-plan/paths-Codex.json.xz). The term can be present at the final comparison in both visits. An additional language rule cannot distinguish the two stores at that point.

`cart_payment_view` 2524, `line_payment` 2536, `payable_amount` 2581, `cart_charges` 2611 and `spending_hold` 2660 must share units and fee inclusion. Verify a quote or maximum at dispatch only when the offered tool enforces it. If the task requires that assurance and the tool lacks it, decline the charge. Never invent a field or reissue an uncertain debit. Probe visible changes, a store revision after the last read, supported and unsupported bounds, quote expiry, same-total substitution and ambiguous receipts separately.

### Rejected writes and repeated internal decisions

Eight permanent refusals produce repeated write attempts. `pending_write` means the previous effect still needs reconciliation. `failed_edits` records a different condition. Use evidence from the next observation before treating a timeout as a rejection. Key a confirmed denial by the operation, item, requested quantity and observed revision. A different line or changed revision must remain eligible. The [retry trials](paths-Codex.json.xz) include four genuine recoveries lost by a two-attempt cap in 24 duration cases.

The separate stress comparison records 47 stale-line vetoes in eight visits and 36 missing-consent vetoes in 34. Ten visits have multiple vetoes. A local veto can waste planning time even when no write was issued. A new customer message cannot refresh stock and another store read cannot provide a missing authorization. In `turns`, `gate`, `order_reserve` and `finish_keep`, choose a recovery only if its result can change the decision. Reserve the last safe end. Compare blocked and recoverable visits with one remaining action, one spare contact and a mandatory later duty.

### Product and quantity evidence

The [mixed comparison](../v83-plan/products-Codex.json.xz) retains 20 successful outcomes of 138, including 12 correct refusals, and five wrong purchases. The 74 stress visits retain 16 successes and six wrong purchases. The new dialogue candidates match the earlier indexed decisions. Reading the declared count more often gives 42 successes but eleven wrong purchases. More baskets reach checkout before underlying compatibility problems have been resolved. Keep basket evidence, quantity interpretation and payment authorization separate.

1. `entry_item` 3533 can clamp an invalid reference onto an endpoint. Check bounds and ownership before additions or removals. Probe index zero, past-end references, absent targets, linked items and valid endpoints.
2. `take_heard` and `take_changes` update `told`, `dropped` and active facts. A spelling variant may duplicate a fact. A restored fact can stay hidden. Removing an older value after adding a replacement can remove the replacement. A declaration of no preference can leave a spoken constraint alive. Preserve the source phrase, normalize only supported aliases, validate replacements per item and apply a confirmed correction once. Distinguish an unanswered question from a revoked requirement. Only four of twelve controlled fact histories currently pass.
3. `needs_now` 3259, `fill_facts` 3971, `choice_due` 7182, `need_holds` 11261, `check_cart` 11744, `plan_holds` 12467 and `line_items` 13150 operate on the requirements that arrived. Compare a partial answer with a complete one. Validate fit, coverage and alternatives before broadening quantity reads. A unit count, a pack size and a monetary amount are distinct. Test conflicting fields, fractional units, sparse descriptions, duplicates, stock loss, linked variants and renamed tools.

## E. Assign decisions by the evidence available

Use model output for candidate meanings of unfamiliar paraphrases, negation, speaker attribution, referents and which item a correction concerns. Retain the supporting words and alternatives. The code can check the original transport, buyer-defined wording, question, turn, item identity, amounts, strictness, stock, price revision, receipt and remaining action budget. Reject an interpretation that conflicts with that evidence. An exact signal must be tested with both the true signal and an almost identical non-signal. A routine acknowledgement with no special contract cannot authorize payment. If meaningful ambiguity remains, use one targeted question when the budget and customer allow it. Preserve mandatory duties and an honest end otherwise.

No new model or tool call is part of the selected change. Simulated response styles and exact-prefix replay test consistency with supplied evidence. They cannot establish how frequently any phrasing occurs or how a fresh provider would respond.
