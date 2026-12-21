# Why v95 still pays, edits or refuses incorrectly

21 December 2026 in Berlin · [Coverage and replay](README.md) · [Frozen control](../../freeze-agent-v95-Codex-2026-12-21.md) · [v96 decision](../../update-plan-agent-v96-Codex-2026-12-21.md)

## Read the evidence by operation

The [v95 physical record](../v95-build/validation-Codex.json) contains 1,916 incorrect visits in 34,640. The 1,636 prohibited payments, 464 prohibited cart changes and 144 missed purchases are overlapping flags. A bad edit can precede a charge in the same visit. A correct refusal can still waste a step or claim no product fits. Every comparison below uses the same shopper and the same store for both programs. The [22-panel input definitions](../v95-plan/contracts-Codex.py), [v94 control and trial records](../v95-plan/decision-Codex.json) and [v95 corrections](../v95-build/deltas-Codex.json) identify each row. Group names refer to local tests. No race score can be inferred.

[Follow-up on overlapping failures](overlap-Codex.md) identifies 368 visits with a forbidden edit followed by payment and 96 with the edit alone. Another eight paid the wrong replacement after a permitted write failed. The first actionable discrepancy is at the edit decision in all three groups. The authority histories, forced vetoes and loss of 26 legitimate purchases under a permanent pause set separate acceptance tests for each repair.

| Failed v95 panel | Correct / total | Prohibited payment | Prohibited edit | Missed sale | First discriminating evidence to investigate |
|---|---:|---:|---:|---:|---|
| between | 2,576 / 2,688 | 112 | 0 | 0 | Delivery predicate after a verified edit |
| conditions | 560 / 672 | 112 | 0 | 0 | Same answer on other cart histories |
| replies | 832 / 896 | 64 | 0 | 0 | Paid delivery with a valid total |
| nursery | 1,728 / 1,824 | 64 | 0 | 0 | Paid delivery plus 16 substitutions and 16 reduced quantities |
| boundary | 2,128 / 2,304 | 176 | 144 | 0 | Alternative, conditional or priced permission |
| field | 2,880 / 3,072 | 128 | 48 | 64 | Label plus grant, stronger instruction or unknown reply |
| fresh | 1,520 / 1,536 | 0 | 0 | 16 | Withdrawal versus renewed authority |
| holdout | 960 / 1,024 | 64 | 48 | 0 | Replacement amount |
| lamps | 2,208 / 2,400 | 192 | 0 | 0 | Other conditional form, later increase or revised amount |
| new | 448 / 480 | 32 | 0 | 0 | Empty or reported answer |
| paper | 4,096 / 4,160 | 64 | 0 | 0 | Revision during dialogue |
| scope | 644 / 768 | 124 | 8 | 0 | Topic, merchant, incomplete answer or unrelated fee |
| studio | 2,208 / 2,544 | 168 | 96 | 64 | Literal text, color, shortage, revised quote and conditional waiver |
| tape | 784 / 1,056 | 272 | 120 | 0 | Edit-only order, changed amount and unit, repeated grant |
| water | 3,104 / 3,168 | 64 | 0 | 0 | Repriced or revised permission |

The other seven panels are complete on these fixtures. Preserve ceilings 1,024, currency 576, interaction 1,024, loop ties 256, scheduled 2,304, turns 512 and wording 352. The four newly repairable groups above share one specific predicate. The 128 other conditional lamp failures do not move in the selected experiment. Their wording and surrounding evidence require separate attribution.

## Where the data changes

The [field index](state-Codex.tsv) identifies direct writers and readers. [Functions](functions-Codex.tsv) link each local assignment, read, call and feature. [Bytecode flow](flow-Codex.json.xz) retains alternative origins, and [the compiled name index](variables-Codex.tsv.xz) gives the individual locations. A direct static count excludes mutation through a reference. The [component trace](components-Codex.json) checks that distinction on actual receivers. For example, a direct writer without a direct reader on `Item.musts` does not establish dead state.

* [Creation](../../agent_v95.py#L14694) constructs a fresh `Loom` for the episode. [The index](graph-Codex.json) covers 38 classes, 1,284 functions, 128 lambda scopes, 19,060 name slots, 602 fields, 262 fields with multiple writers and 179 crossing feature boundaries. There are 44,796 compiled loads with 1,697 multiple-origin sites. [The 105 guarded loads](conditional-Codex.tsv) span 40 local names, 35 in `note_reply`. A potential uninitialized load in bytecode is a branch-review lead. It does not by itself establish an exception.
* [1,067 interleaved visits](trace-Codex.json) covered 295 of 306 `Loom` fields and 2,915,224 field accesses. Of those fields 163 were read and 284 were set. Constructor activity accounts for much of the write coverage. An additional [1,127,947 component observations](components-Codex.json) include 48 fields used outside their declaring class. The generic sample did not cover 11 `Loom` fields, including `card_ok` and `bill_grant`. The [26 paired, targeted histories](trace-terms-Codex.json.xz) include literal approvals, seller replies and changed totals. Their trial side is `guard96`, which precedes the final field-name correction.
* [Scope recording](../../agent_v95.py#L1584) uses a stack with a guaranteed pop. Attaching its decorator to a newly inserted helper silently moved the scope in the original proposal. That bug survived outcome scoring and failed a trace comparison. Verify method ownership on every subsequent insertion.

| Field in frozen v95 | Writer / reader functions | Observed gets / sets | Decision that depends on the value |
|---|---:|---:|---|
| `pay_term` | 4 / 9 | 10,098 / 3,859 | Payment cap and strict equality independently of the general budget |
| `cart_rule` | 1 / 1 | 1,772 / 1,127 | Whether the previous turn's edit policy is still recognized |
| `delivery_turn` | 1 / 3 | 5,537 / 979 | Whether the current turn blocks payment |
| `delivery_term` | 1 / 1 | 676 / 795 | Conditional amount retained by the dialogue handler |
| `mandate` | 5 / 8 | 16,483 / 1,436 | Stop or hold across independent permission paths |
| `cart_lines` | 3 / 28 | 33,418 / 1,900 | Quantities consumed for checks, assignment and pricing |
| `cart_at` | 2 / 19 | 79,989 / 1,903 | Revision invalidation for price and quantity evidence |
| `cart_seen_at` | 8 / 6 | 79,058 / 2,576 | Whether a view can supersede an earlier receipt |
| `payment_receipt` | 5 / 4 | 30,476 / 3,271 | Normalized total, units and charges |
| `total_told` | 2 / 4 | 209 / 1,080 | Disclosure tied to an existing planned duty |
| `checkout_blocked` | 1 / 7 | 1,939 / 7,668 | Actual reason a proposed payment did not leave the agent |
| `held_call` | 5 / 6 | 734 / 7,623 | Reason visible to the outer planning turn |

## Four related defects with different proofs

### 1. Amount and permission diverge on a new reply

[read_budget](../../agent_v95.py#L2276) and [request_scope](../../agent_v95.py#L2957) recover the initial cap. [note_reply](../../agent_v95.py#L7952) saves `active`, then [record_spending](../../agent_v95.py#L2390) may clear `pay_term`. Some accepted continuations restore it through [the previous-turn rule](../../agent_v95.py#L8205). A shipping condition is outside that branch. [purchase_hold](../../agent_v95.py#L12921) consequently sees an ordinary budget and no buyer ceiling. The ordinary budget may legitimately exceed the customer's stricter limit.

In [the one-cent counterexample](trace-terms-Codex.json.xz), the buyer permits editing, imposes free delivery, then explicitly withdraws that condition and asks to pay. The quote is 1,176 cents and the buyer's cap is 1,175. The third reply changes `pay_term` from `(1175, False)` to empty. v95 pays 1,176. Retaining a separate cap blocks the charge. The paired equality case still succeeds. The [768 price tests](limits-Codex.json) show why an unconditional carry or an unconditional release fails. Carrying without release loses 64 valid orders. Releasing without a ceiling leaves 192 prohibited payments. Only an authenticated withdrawal of the specific price rule may remove its copy. A fee waiver cannot erase a ceiling or an outstanding quote.

### 2. A correct sum cannot establish free delivery

[cart_charges](../../agent_v95.py#L2631) normalizes charge labels, then returns values. [receipt_cost](../../agent_v95.py#L2646) can validate a correct sum even if delivery is positive. [quote_lines](../../agent_v95.py#L13431) checks item identities, counts, currency and totals. [checkout_observed](../../agent_v95.py#L13515) writes a receipt whose `fees` no longer identify delivery. [cart_payment_view](../../agent_v95.py#L2544) can select a raw view or this receipt. An identical list of numbers can describe free shipping plus handling or paid shipping plus free handling.

In the [slack-cap experiment](stress-Codex.json) v95 pays all 64 cases in each of the positive, missing and later-increased conditions. The increase occurs after a verified zero and remains below the price cap. A blanket hold loses the 64 real zero-fee purchases. Inspecting only a raw view loses 24 of those 64. [Receipt provenance](second-Codex.json) restores them. It must be tied to the exact current receipt and a matching view, with a new observation replacing earlier evidence.

The [separate-fee study](scope-Codex.json) exposed an additional regression. Requiring all charges to be zero or a single anonymous amount loses all 320 valid orders. Separating service and handling restores 192. A narrow, explicit checkout-limit waiver restores 64 more. Treating every shipping-prefixed key as a price still mistakes a shipping address for a second fee. The [final choice](decision-Codex.json) recognizes named monetary fields, requires a unique supported zero, revalidates the raw quote, and keeps independent fees in the full amount. Boolean zero, conflicting duplicate charges and missing delivery remain insufficient.

### 3. A message counter does not prove delivery of a quote

[send](../../agent_v95.py#L7889) dispatches the question and [note_reply](../../agent_v95.py#L7912) advances `msg_used` even when delivery fails. A direct request for the total activates a one-turn hold. An unpriced “May I place your order?” followed by “I approve” advances the turn without delivering the amount. [total_done](../../agent_v95.py#L10246) and [tell_total](../../agent_v95.py#L10249) serve the planned workflow. A later ad hoc request need not have an entry in `process`. [approval_context](../../agent_v95.py#L10288) combines cart, amount, unit, outstanding needs, triggers and charges. [purchase_duty_hold](../../agent_v95.py#L10343) cannot infer a missing ad hoc obligation from those alone.

The [quote-only test](stress-Codex.json) prevents all 64 undisclosed approvals and preserves all 64 explicit withdrawals. An indefinite hold loses those 64 purchases. The [1,216 extension cases](extension-Codex.json) distinguish the correct quote from a one-cent error, an increased amount, seller text, failed delivery, repeated requests and two orders of conditional replies. The first combined trial still paid 128 paraphrases. The [separate language intervention](boundary-Codex.json) closes them and shows why tests for reported words, printed labels and legitimate release are necessary. The current proof accepts one precise delivered quote and approval format. Broader natural language generation and proactive scheduling of a new contact remain separate work.

### 4. A correct veto reaches the wrong recovery path

[Runtime.act](../../agent_v95.py#L2107) clears per-action reasons and writes `checkout_blocked` on rejection. [carry_out](../../agent_v95.py#L14413) can copy this to `held_call`, but [order_proven](../../agent_v95.py#L13719) can try a payment while processing a refusal. [turns](../../agent_v95.py#L14662) sees an empty hold. [finish](../../agent_v95.py#L13097) later sees the actual rejection. [quiet](../../agent_v95.py#L12982) can then report no matching product. In [one three-line order](trace-terms-Codex.json.xz) the quote exceeds the limit by one cent. Both branches decline. Propagating the current rejection removes one of 18 model requests and gives a neutral explanation. Just changing the message saves no call. Globally clearing the shared field at every turn can erase unrelated recovery evidence.

A second issue occurs after correctly blocking payment. [whole_cart](../../agent_v95.py#L13199) revisits two product cards on some sparse orders even when that cannot satisfy the buyer's remaining requirement. [The first joint trial](second-Codex.json) costs 18 extra visits with two reads each on the stress set. [The isolated stopping trial](boundary-Codex.json) removes that overhead. It requires the very same blocked action, unchanged step, message, cart revision and approval context, exhaustion of contacts, no outstanding choice, process, write, event or checkout refresh, and valid refusal arguments. Never treat a blocked action as a store refusal, a payment or permission to edit.

## Independent work that remains necessary

| Path and earliest unresolved distinction | Consequence and discriminating experiment |
|---|---|
| [note_cart](../../agent_v95.py#L10957) → `pending_write`, `cart_lines` → [checkout_quote_cart](../../agent_v95.py#L13428) → [quote_lines](../../agent_v95.py#L13431) → [checkout_observed](../../agent_v95.py#L13515) | An amount failure can prevent an otherwise unambiguous count update. Each of the conflict and Boolean-fee sets has 24 incorrect outcomes, including 12 visits without a terminal action. Keep confirmed counts apart from authority to pay. Reject duplicates, substitutions and quantity changes. Reserve the last action. A substitution needs renewed approval even if cheaper. |
| [opening_block](../../agent_v95.py#L2091), `mandate`, `cart_pause`, `cart_rule`, `refused_baskets`, `held_grant`, [reply_holds](../../agent_v95.py#L10582) and [approval_hold](../../agent_v95.py#L10327) | Rephrased “same,” a reported grant, a changed color, a failed message and a real restart can share words. Vary speaker, product revision, target action and actual contact history independently. Keep edit-only authority, no-change authorization, one-time permission and spending limits separate. None of the 464 prohibited edit flags is corrected by fee proof. |
| [bind_fits](../../agent_v95.py#L2996), [trail_chains](../../agent_v95.py#L8522), [link_plan](../../agent_v95.py#L12547), [assignments_fit](../../agent_v95.py#L12874), [run_cart](../../agent_v95.py#L4580) and [checkout_refused](../../agent_v95.py#L13309) | A change of connector, pack count or stock is different from a second proposal for an already failed edit. Retest the [coastal controls](../v94-dependencies/coastal-Codex.json), line coverage and the 16 repeated operations independently. The [lighting store](../v95-build/beacon-Codex.json) still misses 48 explicit withdrawals and eight later restocks. Selection under changing inventory has no measured gain here. |
| [bound_key](../../agent_v95.py#L11351), [review_stamp](../../agent_v95.py#L11602), [review_verdict](../../agent_v95.py#L11634), [ruled_lines](../../agent_v95.py#L13004) and [compare_gap](../../agent_v95.py#L13820) | Distinguish stale evidence, shared preview objects and unresolved model answers by changing one source or revision at a time. Test cold and warm cache with the same final cart reached through different actions. Never infer authority from a cached favorable product score. |
| [Current and older checks](../v95-build/validation-Codex.json) and [broader digests](../v95-build/observations-Codex.json) | Five inherited groups remain incomplete. The retained 7,392-row comparison includes 184 unauthorized payments, 176 misses and eight repeated refusals. The shortened ending does not repair the four extra seven-call false explanations in the card study. Test the literal-only and direct-veto paths separately. |

The row labels locate residuals. Only differences reproduced by controlled interventions establish a specific causal repair. Aggregate counts, conditional bytecode loads and unobserved variables alone cannot establish one.
