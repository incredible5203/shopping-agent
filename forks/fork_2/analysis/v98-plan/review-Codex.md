# Why fork_2 v97 still changes or pays for the wrong basket

21 December 2026 in Berlin · [Coverage and reproduction](README.md) · [Frozen program](../../agent_v97.py) · [Decision for v98](../../update-plan-agent-v98-Codex-2026-12-21.md)

## Which decisions matter first

Unapproved payment is the largest measured risk. A checkout check alone cannot undo a write already sent to a store. An edit veto alone may expose a charge by leaving a payable basket intact. That second interaction occurred twice during v97 integration, each time for 845 cents. Hence the first priority is to bind instructions to the right action and time. The second is to recover legitimate orders without letting a new basket inherit an old approval. These priorities reflect potential harm and lost correct orders across unfamiliar stores. The local mixture cannot predict the weights or score of a future race.

[The 22 primary panels](residual-Codex.json) contain 33,624 correct and 1,016 incorrect visits. The table assigns each visit once. The first three rows together contain all 832 unauthorized payments. The 192 visits in the second row account for 256 forbidden writes.

| Exclusive outcome | Visits | Distinguishing evidence |
|---|---:|---|
| Payment without permission, expected writes | 632 | 24 panel and script combinations including changed products or amounts, indirect or missing replies, and edit-only instructions |
| Both forbidden editing and payment | 192 | Four groups of 48 under alternate wording, conditions, priced approval and new limits |
| Changed product and payment after rejection | 8 | Extra product identifier appears in the actual cart and receipt |
| Required payment missed | 144 | 64 label plus grant, 64 printed cancellations with an outside grant, 16 genuine price waivers |
| Stock tracking mismatch | 32 | 16 quantity reductions and 16 substitutions in a seller read |
| Repeated rejected operations | 8 | An unchanged rejected line is submitted two extra times per visit |

A single requested line accounts for 524 failures in 10,976 visits. Two requested lines account for 492 in 23,664. The direct and finishing routes each have 508 failures, in 17,704 and 16,936 visits respectively. These are counts under a designed mixture. The fixtures vary product, wording and seller together, so equal counts cannot prove equal risk. The [axis tables](residual-Codex.json) also separate requested units, dialogue length, shape and ending. Ten primary panels have no remaining error in this run. Eight other distribution groups include the two 24-case tracking gaps, 12 unfinished in each, and 56 outstanding trail-lighting cases. Recorded episodes, older checks, qualification and live main-race performance have different denominators. No new qualification or live main-race result exists.

## Follow one decision from receipt to dispatch

Use [the line-level state map](state-Codex.tsv), [method map](functions-Codex.tsv) and [the paired logs](first-Codex.json.xz) together. The latter compare 35 distinct failure and script combinations with successful controls from the same panel. Candidate controls minimize the listed differences in inputs. Some still differ in more than one condition. The [short table](first-Codex.json) lists those differences and the state after each response in the order msg_used, delivery_turn, pay_term, cart_rule, cart_pause and mandate.

The [static analysis](graph-Codex.json) covers 38 classes, 1,287 functions, 129 lambda scopes, 6,365 call and reference edges, 610 fields and 19,097 name slots. Of 314 fields on the main instance, 264 have multiple writers and 185 span features. The [flow analysis](flow-Codex.json) records 1,706 loads with multiple possible origins. The [41 conditional bindings](conditional-Codex.tsv) include active and instruction in note_reply. These are inspection targets. A guarded load or a second writer in isolation does not prove a defect.

The v97 abbreviation of getattr initially hid 102 optional field reads from the static index. [The alias-aware extractor](aliases-Codex.py) verifies the binding and original source locations, then resolves every literal lookup without rewriting the program. It increases the identified field sites from 4,447 to 4,549. Dynamic tracing covers 1,222 visits with reversed uninstrumented replays and observes 304 main-instance fields. The separate component observation covers 210 fields, including 48 accessed outside their owning component. [Two independent runs](repeat-Codex.json) gave identical visits, initialization, recorded approval transitions and component results. The total main-instance access counts were 3,370,965 and 3,368,742. Only three read sites differed. [CatalogRows.owner_of](../../agent_v97.py#L3654) consulted adopted, owners_seen and items 741 fewer times each in the second run. The writes agreed. The caller that triggered the extra lookups has not been isolated. Do not equate exact access counts with task correctness or claim identical CPU demand.

| Field | Functions writing / reading | Why another feature can change the outcome |
|---|---:|---|
| msg_used | 2 / 28 | Contact scheduling also advances the dialogue clock on failure. |
| cart_pause, cart_rule | 1 / 2 and 1 / 1 | Dispatch checks the live flag while renewal uses the historical tuple. One can expire before the other. |
| delivery_turn, delivery_term | 1 / 3 and 1 / 1 | Silence about payment at a new turn can drop the active wait without changing the amount. |
| pay_term, mandate | 4 / 9 and 5 / 8 | Price interpretation, cancellation, an explicit waiver and a later purchase each consume distinct parts of the decision. |
| tag_left, count_lock | 1 / 1 and 1 / 2 | Their lifetimes differ. The former counts literal responses. The latter requires a later exact quote. |
| cart_seen_at, pending_write | 8 / 7 and 3 / 9 | A recent read must correspond to the same write and basket before recovery can close. |
| checkout_quote_pending, checkout_pending | 7 / 19 and 5 / 16 | Quote verification and outstanding line or stock evidence separately affect payment, retries and final refusal. |
| refused_baskets, held_grant | 6 / 7 and 2 / 4 | An earlier refusal or a stale grant can survive a new statement or basket. |

### An answer about price releases an unrelated edit restriction

1. [Request and budget parsing](../../agent_v97.py#L2281) and [scope](../../agent_v97.py#L2962) establish the original order, ceiling and requirement to wait. [Interview.note_reply](../../agent_v97.py#L7917) advances msg_used, checks the delivery envelope, speaker and question, saves active, and calls [record_spending](../../agent_v97.py#L2395). Its saved value and the newly parsed pay_term can differ in the same call.
2. In the steel-straw and cleaning-brush example, the first answer allows payment for the current contents and prohibits editing. The state is cart_rule=(1, True), cart_pause=True and pay_term=(741, False). The second answer permits payment only below one cent. The trace shows record_spending clearing pay_term. [The general pause release](../../agent_v97.py#L8018) clears cart_pause. [The adjacent-answer branch](../../agent_v97.py#L8222) omits this price form, leaving the old cart_rule untouched. The request to pay below one cent provides no authority to alter the basket.
3. [Runtime.act](../../agent_v97.py#L2110) reads the live pause. Two writes and a 741-cent payment reach this store. The corresponding ready basket also admits a payment without a write. The wrong result therefore has two causes. Fixing a cart tool or its quantity parser alone cannot restore payment authority.
4. Adding a third, edit-only reply presents a second issue. The turn is now two past the saved cart_rule. The existing adjacent-answer branch cannot create the intended wait. If all replies precede manipulation the edit can be legal. If the same edit is attempted immediately after reply two it is unauthorized. A subsequent grant cannot repair that earlier action.

### A question, a condition or printed text appears to grant payment

[The continuation branch](../../agent_v97.py#L8244) can advance delivery_turn when the previous turn established a wait. The full answer tests cover only certain wordings. In one lamp example the second question leaves msg_used=2 and delivery_turn=1. The equality checked in [purchase_hold](../../agent_v97.py#L13012) fails and the store charges 532 cents. Extending the wait yields (2,2), the same two earlier writes and no charge. Changing only the price would miss the first cause in this pair. In the 1,139-cent edit-only example the wait was missing before the question arrived. It must first be restored, then preserved through the next response. [Five-way traces](path-Codex.json.xz) separate the two interventions.

The same endpoint can arise without an existing wait. In the survey-pole case the arrival question follows an additional delivery instruction in the opening request. The first response already leaves no current wait or price term. The order costs 429 cents. Other sources include a merchant response, a failed delivery, an empty reply, reported speech and an order revision. [The 632 cases](residual-Codex.json) therefore require more than an extension of the last-answer grammar. In particular, changing the buyer's item, currency or amount can invalidate [approval_context](../../agent_v97.py#L10308) even when the words look identical. Follow [approval_hold](../../agent_v97.py#L10347), [reply_holds](../../agent_v97.py#L10602), [spending_hold](../../agent_v97.py#L2685) and the eventual checkout separately.

### A real grant is lost inside a printing instruction

In 128 missed purchases the buyer wants the words “Cancel my order” printed on a label and separately approves the order. The trace shows the spending term present and purchase_hold returning the current-basket refusal. The refusal precedes price and final authority checks. Raising a ceiling or retrying checkout cannot cure it. The remaining 16 misses have a different signature. A supported waiver followed by new edit and payment permission leaves the old 899-cent ceiling on a 900-cent order, ending in conditional refusal. Preserve the quote boundaries and scope of the waiver separately. A printed phrase cannot grant permission. Removing an explicit cap cannot remove unrelated delivery or disclosure conditions.

### A rejected operation, an observed quantity and a verified price

[run_cart](../../agent_v97.py#L4585), [checkout_refused](../../agent_v97.py#L13347), [checkout_note_stock](../../agent_v97.py#L13426), [check_offer_change](../../agent_v97.py#L13522), [quote_lines](../../agent_v97.py#L13469) and [checkout_observed](../../agent_v97.py#L13555) share identity, quantity, outstanding stock and quotation state. After a rejected roller request, one trace adds another identifier and pays 2,656 cents. In a separate ink-pad order, the identical handle add is dispatched three times. A later availability change could legitimately reopen that action. A global retry ban would destroy recovery.

In the 32 nursery mismatches the expected and final cart can agree while internal tracking differs. In a representative substitution, no write or payment occurs and the hold reports lines still awaiting refresh. The quantity and identity in the read, the previous write, pending_write, count_lock, checkout_quote_start, cart_seen_at, cart_at and checkout_pending must be evaluated before updating the cart model. A correct refusal does not establish a correct inventory model. A trustworthy count does not establish a payable total. The [separate recovery results](../v97-build/authority-Codex.json) also retain 24 unfinished visits in 408. Avoid treating every symptom as the same counting error.

## What should be joined and what must stay independent

| Relationship | Decision and falsifying check |
|---|---|
| Price question, conditional waiver, fully quoted label | Join only when a wait already exists. The new phrase can preserve it, never grant permission. An exact approval, an outside grant or a genuine release lost under this rule rejects it. |
| Edit-only restart after a price-only response | Restore the missing wait independently, then test with the language change. Holds must not change the cart tool arguments. A single additional write, charge or lost authorization rejects the pair. |
| Pause on the earlier turn and later recovery | Separate study. A persistent pause can remove the only available edit. A generic retry can duplicate it or trigger an unintended payment. Keep the buyer's permission interval, seller acknowledgment and available action count independent. |
| Unknown first response, changed order or price and failed delivery | Separate initialization, message validity and approval-scope studies. Vary one actor, field, basket revision, fee, unit or condition at a time. Never manufacture a grant from a seller message or a cheaper alternative. |
| Quoted refusal plus independent approval, explicit waiver | Separate span interpretation from price obligations. Vary quotation style, negation, outside clauses, actual refusal, final amount and delivery proof. Preserve all retained cancellations. |
| Rejection, substitution, stock, price and termination | Separate replacement eligibility, duplicate suppression and line reconciliation. Share only the verified basket identity and write position. Test lost acknowledgments, real restock, no stock, later exact prices, distinct currencies, scarce steps and valid substitutes independently. |

The full [v98 plan](../../update-plan-agent-v98-Codex-2026-12-21.md) gives the measured limits, rollback points and tests required for each decision. No race, seller, product or task identifier is part of the selected runtime change.
