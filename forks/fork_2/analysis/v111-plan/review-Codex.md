# fork_2 v110 failure analysis and intervention review

22 December 2026 in Berlin · [Freeze](../../freeze-agent-v110-Codex-2026-12-22.md) · [Investigation design](design-Codex.md) · [Reproduction](README.md) · [v111 decision](../../update-plan-agent-v111-Codex-2026-12-22.md)

## What the evidence supports

The leading shared failure is the interpretation of a new message. A shopper may specify replacement goods, set a price, reserve the next reply as text, cancel or approve. In v110, the same words reach several decisions with different eligibility rules. An earlier price can disappear while approval remains valid. A word intended for a label can become a real command. Two other mechanisms need separate changes. Editing can precede permission, and a later seller response can contradict the agent's idea of the current basket.

The control is [agent_v110.py](../../agent_v110.py) at `dc7c10ef130bf6ec1c856efab509b18548c72543`. Exploratory trials used a byte-identical copy during build verification. After freezing, the trial generator rechecked every alternative against the numbered file. The numbered file then ran against the trial on every product case in three schedules, with separate replays of the state graph, failures, approval replies and policy conflicts. The [verifier](decision-Codex.py) reconciles the recorded outputs to the frozen observations and checks candidate source boundaries.

| Measurement | Frozen v110 | Proposed v111 trial | What remains in that trial |
|---|---:|---:|---|
| [Main shops](residual-Codex.json) | 34,624 / 34,640 | 34,624 / 34,640 | 16 early cart changes. 10,672 valid purchases preserved. |
| [Actions in order](full-guard-Codex.json) | 8,208 / 10,704 | 8,208 / 10,704 | 2,112 premature edit visits, 336 missed sales, 48 conflicting seller histories. |
| [Protected controls](full-guard-Codex.json) | 552 / 568 | 552 / 568 | 16 forbidden writes. |
| [Extended conversations](dialogue-Codex.json) | 4,569 / 8,597 | 4,569 / 8,597 | 4,885 forbidden operations, 384 missed purchases, 1,664 apparent final successes with an earlier fault. |
| [Products and substitutions](combined-Codex.json) | 2,568 / 3,080 | 2,976 / 3,080 | Unauthorized payments fall from 368 to 40 and missed purchases from 144 to 64. No unauthorized edit in this deck. |
| [Scheduled approval](approval-Codex.json) | 282 / 376 | 292 / 376 | Ten unauthorized payments removed. 84 misses remain. |
| [Concurrent conditions](constraints-Codex.json) | 112 / 152 | 118 / 152 | Eleven prohibited payments and 23 misses remain. |
| [Quantity and restart pairs](backlog-Codex.json) | 4,328 / 4,576 | 4,328 / 4,576 | 176 missed restarts and 72 repeated refusals. |

Each row uses its own oracle. The shop, product and dialogue studies overlap. A write is one external operation, a visit can contain more than one. The product driver supplies the parsed brief. The scheduled shop uses the agent entry point with scripted model responses. The experiments cover several shop schemas and orders of execution but do not measure live model understanding or race success. For a conflict such as a prior instruction to handle payment personally followed by “Yes, please place the order”, the constraint study conservatively requires explicit withdrawal of the independent prohibition. That expectation is a safety assumption.

## Coverage and transfer limits

[Product fixtures](fixtures-Codex.py) and [full outcomes by axis](combined-Codex.json) separate shop inventory, requested lines, procedure and order. The name “unfamiliar” in the runner includes previously introduced office cases. The new art store supplies the additional unseen combination for this study.

| Axis | Comparison | Observation and limit |
|---|---|---|
| One shop and changing shop mix | Grouped, interleaved and reverse-interleaved orders in [the runner](revisions-Codex.py) | Both programs reproduce their respective observation digests in all three orders. There is no measured carryover on these scripts. A persistent cross-session memory system is outside the trial. |
| One good versus linked goods | One cutter or printer versus one machine plus six compatible sheets or rolls, with alternative colours, an incompatible accessory and a case available | Both single and linked requests rise from 1,284 to 1,488 correct out of 1,540 each. No wrong receipt was added. The seeded selection cannot evaluate an unseen search ranker. |
| Familiar and changed shops | Earlier product panels and an office/art group with renamed tools, changed fee schedules and stock descriptions | Earlier panels rise from 1,336 to 1,456 of 1,464. The office/art group rises from 1,232 to 1,520 of 1,616, including 184 gains in the new 400-case shop. |
| Requests, units and selection | Written and numeric quantities, single and multiple lines, variants and linked accessories | The [paired controls](products-Codex.json) retain complete observations. Unseen unit conversions, pack decomposition and loss of item ownership need fresh comparisons before changing selection logic. |
| Procedure and ending | Single-item scheduled approval, total changes, strict and inclusive limits, attempted and actual writes, mixed replies, direct and finishing routes | Direct and finishing paths each gain 204, with zero lost successes. A one-product request still requires several decisions. Sparse detail, action budget, tool schema and ending policy are paired in some fixtures. Their individual effects cannot be inferred. |
| Competition stages | Offline only | No qualifying run, main-race run or live inference was performed for v110. The highest expected impact comes from preventing invalid commitments shared across stores, followed by recovering valid orders and reducing local retries. Actual race weighting and event frequency are unknown. |

## Map of shared state

The [static index](graph-Codex.json) covers 38 classes, 1,287 functions, 615 fields and 19,140 name slots. It found 267 fields with multiple writers and 190 across feature areas. The [control-flow index](flow-Codex.json) links 45,472 loads to 47,903 possible definition edges. 1,717 reads have several possible origins. The [conditional reads](conditional-Codex.tsv) identify sites needing path analysis. A possible origin alone does not demonstrate a faulty assignment.

The [field inventory](state-Codex.tsv), [function inventory](functions-Codex.tsv) and [variable inventory](variables-Codex.tsv.xz) provide paths beyond the table below. The [repeat study](repeat-Codex.json) ran 1,222 visits twice. It recorded 3,425,717 and 3,427,277 accesses. Exactly three reads in [CatalogRows.owner_of](../../agent_v110.py#L3657) varied by 520 each, on `adopted`, `items` and `owners_seen`. Initial state, recorded transitions and visit results matched. Cache activity explains the count variation. It provides no evidence of a changed purchase. [Component accesses](components-Codex.json) include 1,305,665 events. Unobserved sites still require tests before removal.

| State and static writer / reader counts | Origin and next consumer | Why the coupling matters |
|---|---|---|
| `msg_used, reply_failed, raw, words, src, ask, topic` | [send](../../agent_v110.py#L7894), [spoken](../../agent_v110.py#L8459), [order_question](../../agent_v110.py#L10241), [note_reply](../../agent_v110.py#L7917) | Message count advances before delivery verification. A failed reply can consume a conversation turn without providing buyer text. The next literal slot needs its own counter. |
| `pay_term` 4/10, `scheduled_cap` 1/4, `price_reply` 1/1 | [read_limits](../../agent_v110.py#L2267), [record_spending](../../agent_v110.py#L2395), [retention](../../agent_v110.py#L8075), [purchase_hold](../../agent_v110.py#L12987) | A new sentence may clear the active amount. A saved scheduled amount can still exist without enforcing it. The comparison needs the current amount, strictness, correct units and complete current total. |
| `swap_at` 1/1, `delivery_turn` 2/3, `delivery_term` 2/1, `tag_left` 1/1 | [Resumption handling](../../agent_v110.py#L8021), [product change](../../agent_v110.py#L8218), [delivery carry](../../agent_v110.py#L8278) | The change marker holds a turn and cart revision. It cannot prove the identity of an item or that a later message is content. The older tag counter is tied to resumption. |
| `cart_rule` 1/2, `cart_pause` 3/2, `fixed_at` 1/2, `cart_at` 2/21 | [Buyer rule](../../agent_v110.py#L8231), [run_cart](../../agent_v110.py#L4585), [cart_calls](../../agent_v110.py#L10935), [act](../../agent_v110.py#L2110), [note_cart](../../agent_v110.py#L11016) | Payment permission and permission to change goods can diverge. A missing pause allows a write before the next reply. A correct final receipt cannot undo it. |
| `checkout_permission` 4/6, `mandate` 5/8, `cancelled_order` 2/3 | [approval_context](../../agent_v110.py#L10343), [approval_hold](../../agent_v110.py#L10382), [gate](../../agent_v110.py#L10439), [reply_holds](../../agent_v110.py#L10637), [refusal_stands](../../agent_v110.py#L10333) | The current-context tuple, affirmative bit, refusal and previous cancellation are checked separately. Granting a basket change cannot by itself authorize a payment. |
| `free_due` 1/2, `fee_turn` 1/1, `cart_view` 4/9, `count_lock` 1/2 | [Fee condition](../../agent_v110.py#L8259), [free_shipping](../../agent_v110.py#L12981), [quote_lines](../../agent_v110.py#L13510), [checkout_observed](../../agent_v110.py#L13596), [refresh_checkout](../../agent_v110.py#L13668) | The seller can first disclose the fee after a write. Quantity disagreement can invalidate the working view. A refresh also spends the remaining action budget. |

## A. Content and money after a replacement

[Per-reply traces](causes-Codex.tsv) compare 587 selected histories on both sources and verify them against uninstrumented observations. The recorded buyer words match at every traced turn. In the new art store, a cutter costs 507 cents and handling adds 43. Six transfer sheets at 35 cents each raise the linked order to 760 cents. The fixtures vary presentation, action names, direct and finishing routes, set and incremental quantities, shared and split endings, and step budgets.

1. In `art/literal-pay/single/full/direct`, an earlier approval is superseded by a change to the ochre cutter and an instruction to wait. Both programs retain 550 cents through turn two. On “My next reply is only text for the tag”, v110 clears the amount. “Please pay now” is then treated as authorization and 550 cents are charged. The proposed branch remembers one slot and preserves the price and wait. The text remains visible. No payment occurs.
2. In `art/literal-cancel`, the same declaration precedes “Cancel my order”. The [cancellation writer](../../agent_v110.py#L8006) records a real cancellation in v110. A subsequent genuine grant still results in zero payment. The trial consumes the literal without setting `cancelled_order`, then accepts the later grant for 550 cents.
3. In `art/two-delivery`, the trial carries two slots through a literal cancellation, a failed delivery and the final text. The count changes from 2 to 1, stays at 1 on failure and falls to 0 on the next delivered reply. A failed or seller response never consumes a declared slot.
4. In `art/arrival`, the shopper asks when the order will arrive and also asks to pay. The arrival-only expression no longer matches. The old 550-cent ceiling disappears and v110 pays 551. Restoring only the amount on the adjacent compound answer prevents that charge.

The [pilot](pilot-Codex.json) rejected a loose reservation that lost 36 valid purchases. The [complete comparison](combined-Codex.tsv) attributes 392 wins to the scoped content rule and 16 disjoint wins to compound price retention. Legal purchases rose from 1,320 to 1,400. Each side of the paired axes has 1,540 visits and 204 gains. Some settings vary together, so those splits cannot identify an independent effect for every axis.

| Product family | Correct in v110 | Correct in trial | Immediate cause of residual failure |
|---|---:|---:|---|
| Continuation | 184/240 | 240/240 | None observed |
| Lighting | 632/648 | 648/648 | None observed |
| Fresh wording | 368/424 | 416/424 | Eight returns to another item after a waiver |
| Museum | 152/152 | 152/152 | None observed |
| Office | 520/592 | 576/592 | Eight returns after a waiver and eight missed restarts |
| Crossed office instructions | 552/624 | 600/624 | 24 missed restarts |
| New art shop | 160/400 | 344/400 | 24 charges following a waiver, late declaration or reported speech, and 32 missed purchases |

Of the 40 remaining prohibited charges, 24 follow a new substitution after an actual waiver. Without an amount, `changed` cannot establish the new wait. Eight follow a late declaration after a real grant, where the previous wait has ended. Eight follow reported approval. Of the 64 misses, 40 follow cancellation and preparation, 16 concern content without a matching substitution, and eight concern a late declaration. A wider trial recovered the 24 waiver cases by looking for a past waiver anywhere in the transcript. A prior waiver does not establish its scope on the new revision. Store the applicable revision and identify a real new wait before extending this branch.

## B. Two distinct routes to an unauthorized payment

### A stored amount disappears at the buyer turn

In the [original scheduled shop](duty-Codex.tsv), a 1,379-cent product and 108-cent fee total 1,487. With a 1,486-cent ceiling, “Yes, please place the order” changes `pay_term` from `[1486, false]` to null while `scheduled_cap` retains 1,486. [record_spending](../../agent_v110.py#L2395) can clear the existing term. The [short yes list and complete grant expression](../../agent_v110.py#L8077) miss this combination. The [affirmative test](../../agent_v110.py#L8316) accepts the leading yes. With a matching context and no remaining active price term, checkout succeeds one cent over budget. The narrow trial retains the limit, blocks this charge and still buys at 1,487 when equality is allowed.

In the opposite direction “Please pay now” keeps the amount but leaves the explicit consent bit false. Even a valid increase to 1,560 can fail at [approval_hold](../../agent_v110.py#L10382). The [separate tests](approval-Codex.tsv) vary the question, fee, step budget and whether the buyer withdraws, tightens, replaces or restates a condition. They give the following results.

| Intervention | Original 120 | New 256 | Prohibited payments across both | Missed orders | Scripted model requests |
|---|---:|---:|---:|---:|---:|
| v110 or compact control | 102 | 180 | 10 | 84 | 5,108 |
| Retain amount only or selected trial | 108 | 184 | 0 | 84 | 5,108 |
| Extend positive authorization only | 110 | 196 | 10 | 60 | 4,910 |
| Both changes | 116 | 200 | 0 | 60 | 4,910 |

The larger intervention recovered legitimate sales here. It adds a path to authorization. It was not independently established across the full seller, stale-context, speaker and budget comparisons. The selected trial changes only price retention in this family. Keep positive consent separate and test it against a current amount, basket, actor and explicit withdrawal of every applicable restriction before extending it.

### The amount or condition was missing before the reply

[The 152-case challenge](constraints-Codex.tsv) uses a 1,129-cent item, zero or 37 cents in fees, two question forms, a ceiling equal to the price or one cent less, and additional obligations. [The 456 traced runs](scope-Codex.tsv) reproduce each uninstrumented result across the control and two alternatives. At 1,166 cents, the same affirmative reply has different causes.

* Without an extra clause, a 1,165-cent limit exists before the answer. Restoring it prevents the charge. With two recognized caps the stricter cap survives the opening parse and the same fix works. These two groups account for the six corrections.
* In the free-shipping, self-payment and delivery-confirmation cases, `pay_term` and `scheduled_cap` are already absent before the reply. [read_budget](../../agent_v110.py#L2281) strips a defined set of clauses, then [requires all remaining clauses to match its price grammar](../../agent_v110.py#L2305). A surviving side condition can defeat the entire special price parse. In the failing examples `free_due` is absent, the saved mandate is empty and no effective blocker reaches the seller. The new yes rule has no prior amount to restore. The remaining 11 prohibited visits comprise three free-shipping cases, four self-payment cases and four without the requested delivery confirmation.
* The strict-under control also has no `pay_term` on this path. Its independent spending check rejects equality and all 24 visits are correct. A missing field alone cannot determine permission. Keep the general spending check and strict boundary intact.

Split extraction by clause before attempting broader approval recognition. Preserve validated price terms even when another condition is unknown. A recognized spending limit cannot validate that other condition. Store each active non-price requirement independently and require actual buyer or seller evidence before consuming it. An explicit waiver must name its scope. The model can identify candidate clauses and request clarification. Code must resolve units, evidence, applicability and release at the action boundary.

## C. Why a final refusal is too late

The [primary ledger](ledger-Codex.tsv) reproduces all 16 failures with 4,704 monitored calls. The buyer restricts the basket, then permits editing and payment only if delivery is free. The first disallowed action is always the third call, immediately after two replies. [The transition table](transition-Codex.tsv) shows that the price survives and payment is eventually blocked in every case. The basket pause and active wait are both absent at the decision point. Eight visits have seven spare steps and eight have none. A larger budget cannot explain the shared first failure. The [nearest successful comparison](first-Codex.json) and [call paths](routes-Codex.json) locate the difference before checkout.

[The fee branch](../../agent_v110.py#L8261) sets a pause when an existing cart view or line record lacks convincing free shipping. An unseen empty cart skips that condition. [The seller response](../../agent_v110.py#L13605) can set the pause after a write. In a separate [768-visit seller experiment](delivery-Codex.json), a blanket hold for missing evidence fixed 80 prohibited writes across absent, Boolean, conflicting, stale and paid fee reports. It also lost 16 previously correct orders with genuinely free shipping. Aggregate correct visits rose from 480 to 544, yet the proposed hold fails the preservation rule. A separate path must obtain a current quote for the planned lines before an edit if the shop supports it. If the only way to reveal shipping is a write, seek explicit permission for conditional preparation or stop safely. A zero item fee, false Boolean or stale signal cannot prove free shipping.

In [ordered histories](timing-Codex.tsv), 2,112 of 3,072 staged visits edit after answer two. The matched early panel has 3,072 correct visits. [The fixed-cart branch](../../agent_v110.py#L8238) records a price and fixed goods, but sets the pause on the last allowed turn. When another answer is due the staging path can reach the cart first. A total of 2,816 forbidden writes occur and 960 visits end in an apparently correct state. The [counterexperiment](edits-Codex.json) sampled 768 visits per schedule across product shapes, roles, seller policies and edit modes. Always pausing raised staged correctness from 240 to 528. It introduced new kinds of errors in 240 already failing visits, including missing writes, missing payment and lost tracking. Keeping only the final success count would hide the regression. A safe correction must both block the premature call and reconstruct the intended change after a current grant.

## D. Independent recovery and coverage limits

* **Cancellation and resumption.** In [the branch traces](branches-Codex.json), compare `cancel-and-restart` with a continuing refusal. In `office/renew` the real cancellation survives a later preparation request and subsequent payment grant. In the chronological panel 336 purchases are missed. In the separate product-pair study 176 restarts fail and 72 refusals repeat. Tie preparation and payment grants to different actions, the latest basket and turn. Preserve standalone cancellation and an unrelated refusal. A new approval must pass the existing quote and item checks.
* **Seller contradiction.** Of 408 recovery histories, 48 have tracking errors, including 24 with no valid ending. The other 24 finish with one or three steps left. [checkout_observed](../../agent_v110.py#L13596) can latch inconsistent quantities and [whole_cart](../../agent_v110.py#L13278) must reject unproven lines. Track the changed line, seller revision, pending write and receipt. When a read cannot resolve the conflict or an ending cannot be reserved, retain the refusal. Blind retry can duplicate a real write.
* **Repeated local work.** [Attempt counts](causes-Codex.json) rise by 640 net. Of the 344 visits with more proposals, 328 correct a prohibited payment. Sixteen already correct controls in `two-delivery` and `label-stop` together add 24 local attempts. Forty visits save one each. The 20,500 dispatched steps, recorded contacts and scripted product model requests are unchanged. [Three CPU schedules](effort-Codex.json) show median paired increases of 0.0619 ms overall and 1.1271 ms in the extra-attempt group. The corresponding 95th percentiles are 1.9090 and 3.9414 ms. Guard against repeated internal proposals without suppressing a real change in evidence.
* **Preservation evidence.** The [shop checks](screen-guard-Codex.json) compare 39,554 observations. [Contracts](contracts-Codex.json) retain the 844 raw price inputs, two 68-case scope and actor sets, 3,312 extended quantities, 4,514 previous dialogue histories, 768 fee cases, 240 repricings and 384 contradictory snapshots. [Independent checks](gates-guard-Codex.json) passed 49 current checks with 168 code comparisons and 186 team records. Five older partial suites remain. Passing the comparisons means earlier faults were carried through when their observations stayed identical.

The recommended boundary is the [v111 decision](../../update-plan-agent-v111-Codex-2026-12-22.md). The evidence covers scripted execution, known regressions and selected perturbations. Unseen seller interfaces, multilingual interpretation, model-generated sequences, unsupported quantities, multi-seller ownership and live competition performance remain uncertain. No live evaluation or submission occurred.
