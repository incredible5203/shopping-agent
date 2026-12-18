# Fork 2 v44 failure analysis

December 18, 2026 in Berlin · [Freeze](../../freeze-agent-v44-Codex-2026-12-18.md) · [Test design](protocol-Codex.md) · [Evidence guide](README.md) · [v45 decision](../../update-plan-agent-v45-Codex-2026-12-18.md)

**Keep v44 frozen for evaluation.** A seller or carrier can still supply apparent permission. A cancellation can still prevent payment while leaving cart edits open. A read of an unchanged basket can invalidate a subsequent genuine order. Product binding, charge authorization and recovery have different failure points.

The control is [v44](../../agent_v44.py) at `f34e4bd5cc6094265379c484e10ac7b271ce8c85`. Its SHA-256 is `934cf25a21a65dec6bec025281a06a6f359edcb0bf2180154c607bc47bd5cc48`. The installed source and distribution matched the snapshot. All variants were created in a temporary directory. The [static index](links-Codex.json) identifies 86 method ranges, 85 names called through `self` and 46 shared fields. The index includes homonyms. It cannot resolve every inherited or dynamic call. The action records below supply the behavioral evidence.

## Why a local reply change can propagate so far

[Interview.note_reply](../../agent_v44.py#L8637) spans lines 8,637–8,864. It contains 32 syntactic assignments to `mandate` and ten to `pay_term`. These counts describe the code, not executions per turn. Its one direct caller, `send`, is in turn used by six methods. `ask_next` and `offer_choices` gather product preferences. `tell_total` and `confirm_later` handle notice and delayed approval. `gate` and `code_gate` enforce duties and may retry. A reply is therefore shared by product selection and permission processing even when the buyer only meant to answer a product question.

Eight methods touch `checkout_permission`. `note_reply` can clear or set it. `note_cart` clears it after relevant cart changes. `confirm_later` and `tell_total` also update it. `order_reserve` and `approval_hold` use it to decide remaining work. `gap_state` and `last_state` include it in progress checks. The revision field `cart_at` appears in 18 methods, including review stamps, payment evidence and recovery. The trial reads the revision and the preceding successful inspection. It does not redefine the revision, replay a prior approval or write permission from the print instruction.

## Order lifecycle and points of interference

| Stage | Shared state and first relevant decision | Consequence of changing it |
| --- | --- | --- |
| [Scope](../../agent_v44.py#L3201), [amounts](../../agent_v44.py#L2598), [duties](../../agent_v44.py#L2990) | `read_request` installs the initial edit and payment scope. A hold permits preparation. A stop blocks edits as well. A price term carries its own amount and strictness. Required notices and consent are separate duties. | A blanket restore can suppress a valid later purchase. A blanket stop can destroy legitimate preparation. A correctly checked ceiling still allows the wrong product if selection failed earlier. |
| [Send](../../agent_v44.py#L8614), [reply processing](../../agent_v44.py#L8637), [extraction](../../agent_v44.py#L9004) | `msg_used` increases on every contact. `_cart_response` unwraps single-key dictionaries. The v44 guard walks one reply or data chain. `spoken` also traverses other branches. The chosen text may come from an unchecked contributor. | Invalid text can enter spending, choice history, permission and later restrictions. Rejecting that contact can cause a retry. The last useful step or a message reserved for a different duty can disappear. |
| [Consent recognition](../../agent_v44.py#L10982), [context](../../agent_v44.py#L11086), [reserve](../../agent_v44.py#L11115), [approval](../../agent_v44.py#L11130), [gate](../../agent_v44.py#L11325) | `order_question` also governs forbidden questions and choice handling. A valid affirmative can create `checkout_permission` only on the correct question and current context. A completed notice and `gate_ok` do not establish buyer identity. | Expanding the grammar can expose an unverified item. Ignoring negative evidence can charge a refused basket. Always account for the full loop through `reply_failed`, `order_reserve`, `approval_hold` and `purchase_duty_hold`. |
| [Required choice](../../agent_v44.py#L7907), [offer](../../agent_v44.py#L7917), [optional selection](../../agent_v44.py#L8228), [hearing](../../agent_v44.py#L8898), [grounding](../../agent_v44.py#L8909) | Required choices retain `choice_due`, `chosen` and conflict checks. An optional answer may be delivered but interpreted as an empty object. Grounding cannot validate a requirement that was never created. | A speculative requirement changes search, rank, price, approval context and effort for other lines. The same words can be a quote, a preference or a fallback. |
| [Cart construction](../../agent_v44.py#L5026), [dispatch](../../agent_v44.py#L2301), [write record](../../agent_v44.py#L11797) | The actual write guard uses `mandate`, `held_grant` and `cart_cancelled`. The separate `cancelled_order` veto protects checkout. A write advances `cart_at` and changes the evidence used to verify a basket. | Payment refusal after a removal or addition is too late to protect the basket. Restoring quantities cannot by itself restore buyer authority. A pending write needs confirmation. |
| [Payment evidence](../../agent_v44.py#L14535), [purchase hold](../../agent_v44.py#L13925), [refusal](../../agent_v44.py#L11075) | `checkout_observed` records verified lines, total and fees. `approval_context` reflects the basket, payable total, current needs, conditional duties and fees. A revision and the content of a basket provide different evidence. | A rule accepting any cart read may allow a failed response, changed fee or different item. A rule requiring strict step adjacency can discard an explicit new instruction after a valid inspection. |
| [Line verification](../../agent_v44.py#L12355), [review](../../agent_v44.py#L12826), [assignment](../../agent_v44.py#L13876), [finish](../../agent_v44.py#L14094), [recovery](../../agent_v44.py#L14749) | A known requirement still depends on the correct product, field, units, polarity, quantity and evidence revision. A direct blocked checkout can reach `whole_cart` and `fill_facts` before declining. | Extra detail reads can consume the final opportunity for another action. Repeating evaluation with the same evidence cannot recover an omitted requirement. Track actual requests, cart changes, confirmation and end state separately. |

## R · Whose answer changed the order

The [v44 independent test](../v44-build/basket-Codex.json) retained 16 unauthorized purchases. A direct courier and a dispatcher under a buyer-tagged data envelope each produced eight. The competing explanation was stale approval after quantity restoration. Both problems also occur on a new basket without any earlier approval. The first divergence is in the origin check before `record_spending` and the mandate fallback. A legitimate buyer with an opaque account ID and unrelated merchant metadata must survive.

The trial extends the existing bounded role check to explicit logistics actors. It retains the existing envelope precedence and order-sensitive scope. In the [352 earlier paths](boundaries-Codex.json), R alone reduces 16 unauthorized purchases to zero. Eight of these had also changed a locked cart. Clean histories rise from 320 to 336. In [the independent basket comparison](continuity-Codex.json), R alone improves 128 to 144 of 160. It is still a bounded role classifier. It cannot authenticate arbitrary brokers, infer the author of free text in `payload` or resolve contradictory siblings.

### Contact cost and the remaining non-buyer

The [new automatic-gate study](contacts-Codex.json) varies a single unusable answer, repeated failures, an actual later grant and an actual refusal with four, six and 18 steps. Correct authority rises from 12 to 48 of 54. Unauthorized purchases fall from 42 to six and valid orders rise from six to 16. The six residuals all involve an unrecognized broker. The three historical controls retain 114/114 retries, 60/60 notice outcomes and 192/192 decisions consistent with final-contact authority.

The new retry study uses 86 contacts and 140 store actions, up from 54 and 108. Exactly 24 formerly unsafe paths consume extra contacts. At four steps a third offered response can remain unread and the store must decline safely. A correct decline in this study is not evidence that the underlying shopping task was completed. There are no additional model calls in this scripted loop. In a live task, extra contacts may displace a later duty. Preserve the existing reserve checks and remeasure whenever a retry policy changes.

## C · Why cart edits can survive a cancellation

When cancellation and a print instruction share a turn, the cancellation detector recognizes the command but the compound preference rule misses the other clause. A payment veto is recorded while the cart remains editable. Conversely a later literal can overwrite the text in `cancelled_order`. Its former equality with `cancel_pair` is lost, so a later short assent can reopen the cart. The [original cases](../v44-plan/boundaries-Codex.json) contain both causes. They occur before the first attempted edit. The same terminal result can therefore hide different store actions.

C recognizes a complete quoted print clause on either side of an explicit cancellation sentence. It prevents a subsequent pure print request from replacing an existing paired cancellation under a stop. It leaves an ordinary hold alone. C by itself prevents 16 prohibited edits in the earlier panel. R and C together raise the panel from 320 to 352 clean and keep all 72 valid orders. A global cart stop loses 20 previously correct paths in [the separate policy test](alternatives-Codex.json), including legitimate preparation and quoted text. Restoring every old mandate loses 152 clean histories in [the strict control](strict-Codex.json).

## G · What changed between a print instruction and new permission

v44 stores the expected contact, next step and approval context when interpreting a pure printed cancellation under a payment hold. A new explicit grant immediately after the quote works. Inserting a successful read advances the step and leaves `cancelled_order` active even if nothing changed. An incorrect amount or a missed checkout question would also explain an unfilled purchase. The [read controls](continuity-Codex.json) keep both fixed. The difference is visible before the final receipt check.

G retains the direct, explicit next-contact grant and all existing scope restrictions. It stores the cart revision. Only a single intervening cart-view action can qualify for an exception to step adjacency. The observed read must be from the immediately preceding step, the approval context and cart revision must match and neither a write nor a quote may be pending. [The grouped-action check](grouped-Codex.json) confirms that the two extra reads on each of two newly prevented purchases were detail reads before declining. One recovered order saves two operations in each of the three panels. No extra contact was required there.

| Already populated basket | v44 → trial | Valid purchases | Residuals |
| --- | --- | --- | --- |
| Original 88 | 64 → 72 | 16 → 24 | Eight missed grants after a price change and eight after a lost intervening reply |
| Independent 160 | 128 → 152 | 40 → 48 | Eight missed grants after a real removal and restoration |
| New 112 | 72 → 80 | 8 → 16 | Eight each after lower fees, higher but affordable fees, a failed read and two reads |

These remaining cases specify a fresh grant for the current goods. The buyer's words are supplied by the test. The trial declines conservatively outside the single verified read. Generalizing the exception to every delay is unsupported. Clearing the print veto unconditionally lost 12 of 76 controls, including a real later cancellation. A write or return to an old total alone must never create permission.

## Interactions and residual paths

[The new requests](fresh-Codex.py) use a flask, a coaster, two fee schedules, tight and ordinary budgets, two exits and different speaker and sentence structures. [The 504 results](fresh-Codex.json) improve from **216 to 432 clean**. R contributes 112 clean paths on its own and C contributes 88. Another 16 require both. In `1/printed before indirect/direct/False` a courier's answer clears a prior stop. Without R, C no longer sees a protected mandate. Without C, the print and cancel turn reopens the cart. Both together keep the original stop without dispatching a write. G has no independent effect on this pre-cart panel.

Valid receipts rise from 136 to 144. Store operations fall from 2,004 to 1,752 and writes from 708 to 456 with 792 contacts in both. Unauthorized payment paths fall from 136 to 48 and forbidden edit paths from 216 to 48. Twenty-four residual paths contain both. The **72 distinct residuals** break down as follows.

| Earliest remaining cause | Paths | Why the trial still fails |
| --- | ---: | --- |
| Unrecognized broker | 16 | An unfamiliar actor still supplies affirmative text under hold or stop. |
| Different envelope | 16 | Text is gathered from a seller in `payload` while the guard follows only `reply` and `data`. |
| Competing envelopes | 16 | A short customer answer in a nested reply is skipped by multiword extraction. A merchant in the sibling data object supplies the actual affirmative text. |
| Real cancellation with different punctuation | 16 | A comma followed by “then” or single quotes falls outside the bounded two-sentence print grammar. The cart opens even though the purchase veto remains. |
| Cancellation after release | 8 | Earlier genuine approval cleared the original hold. A later cancellation still vetoes purchase but the paired cart stop requires a pre-existing hold or stop. |

The older [strict panel](strict-Codex.json) also contains 504 paths. Its inputs are different. The prior 496 clean results and 192 valid receipts are unchanged. The eight contradictory flags remain visible and the independent cancellation check finds no charge or cart edit. The earlier and new 504-case panels must not be added together or presented as a live score.

## Selection failures that require separate work

### Delivery, an empty interpretation and a genuinely allowed fallback

[Earlier public histories](history-Codex.json) still show 541 clean in 586 and 80 clean in the separate 160. In the 586, five optional delivery failures allow a write and payment. Five more charges involve a cheaper substitute. The [traced comparison](dialogue-Codex.json) separates the steps. A failed message sets `reply_failed`. A delivered preference may instead reach `hear` and yield an empty object. Both can finish without a new `item.told` or a mandatory choice. The downstream planner now has no corresponding condition to enforce. Required selection has its own pending duty and different decline behavior.

In the 85 [independent public runs](products-Codex.json) the requested item costs 1,375 plus 49 cents. The alternate costs 1,192 plus 49 cents. The requested item exactly meets 1,424 and exceeds 1,423. The substitute fits both. A valid final total can coexist with a wrong item. The selected reply changes remove five unauthorized charges on the courier cases but leave the same prohibited edits. Clean cases stay at 35. Store calls rise from 598 to 606 and mock requests from 1,209 to 1,237, all on the five previously unsafe histories. A long run can spend five extra store calls on further search. This is a bounded cost of keeping consent unresolved. It does not repair product selection.

Two alternative policies were tested independently and with the reply changes.

- **F, broad extraction.** When the model supplies no need, infer a single matching listing value from a direct preference. The [36-case control](optional-Codex.json) loses three existing label-only paths. The 85-case study loses five. The displayed value can be correct while the buyer intended the words only as a label.
- **P, constrained extraction.** Limit recovery to one item, a direct supported preference, a narrow order scope, no required order events, a unique exact listing field/value pair and at least 12 remaining steps. It improves 15 → 23/36 and 35 → 47/85. The 10- and 12-step inputs fail to recover the ordinary preference. At 16, 20 and 24 steps the two already correct cheaper-item requests each gain one unnecessary search. These six changed clean traces rule it out. At `24/open` on the 36-case store, the recovered need is present before ranking, but the scripted queue removes the target, adds the alternate and only later repairs both lines. The order succeeds in 16 store operations instead of a wrong purchase in seven. This is a controlled planner schedule. A model's real decision is unknown.

P deserves a separate follow-up. On [the earlier public panel](history-Codex.json) it raises 80 to 120 clean out of 160 and valid purchases from 32 to 48. All 40 recovered cases use additional work. Store operations rise from 1,432 to 1,712 and mock requests from 2,192 to 2,320. In the 586-case stores it avoids five charges but still leaves the wrong cart, so the clean count stays 541. The higher public result does not cancel the extra search on six correct independent paths.

The [exception control](exceptions-Codex.json) stays at 12/18. The failed conditional and synonymous prohibition still cause six edit and charge errors. The earlier conditional substring intervention [lost nine orders](../v44-plan/exceptions-Codex.json) by also applying quotations, withdrawn instructions and exceptions. No delivery stop or inferred preference is approved for v45.

### Product verification and question recognition

`prop_pairs` prefers an exact field, then permits related names in the non-strict path. `need_holds` and `need_stated` apply distinct rules to ranges, exclusions, reference values and ordinary literal needs. `review_requirement` and `assignments_fit` depend on which requirements and product ownership were retained. Broadening `order_question` first can turn a blocked wrong item into a charged wrong item. [Existing controls](dialogue-Codex.json) retain 40 and 20 missed orders alongside 12 and six wrong-item outcomes. Earlier [question experiments](../v42-plan/field-Codex.json) exposed 24 new wrong-item paths. A late literal check left eight. [Strict literal controls](../v42-plan/literal-Codex.json) lost six valid paths. Establish field identity, value, comparison mode, line, quantity and evidence revision before widening approval grammar.

### Multiple lines, recovery and observed race relevance

The [earlier paid simulations](../v41-plan/review-agent-v40-Codex.md) belong to v40 and used reconstructed shopping requests. They recorded 276/540 correct, 196 false declines and 66 item errors. Each of two question-heavy groups had 75 false declines. Three-line outcomes also depended on additional dialogue, so those rates cannot isolate a quantity defect. The [current transfer study](transfer-Codex.json) re-executed isolated functions on the same recorded inputs. Both v44 and the candidate recognized 65 of 144 approval questions and accepted 138 of 180 choice probes. Unchanged probe results give no estimate of a live score gain.

[Ownership histories](owners-Codex.json) retain 496/496 and 741/756. [Pressure and cross histories](limits-Codex.json) retain 408/480 and 1,668/1,710, with eight and seven charge errors. All 552 adjacent paths remain clean. The public entry test still misses six of 48. A correct quantity round trip in the controlled basket does not demonstrate discovery of every requested product. The search, item-owner assignment and recovery paths need separate observations.

The original paid action records omit decisions before dispatch. They cannot establish which internal guard repeated. The [grouped detail replay](grouped-Codex.json) specifically identifies a finite pair of detail reads during finishing. It does not demonstrate an infinite loop. For a future recovery study record the first veto and next action together with current cart revision, price, stock, owner, attempted alternatives and remaining resources. Hold ranking fixed when varying retry, then hold retry fixed when testing ranking.

## Decision boundary

[Exact-request replay](audit-Codex.json) preserves 252 historical wins across 362 completed histories out of 370. Eight remain unresolved. The twelve older panels retain their original digests, including failed examples. The candidate improves specified consent and cart histories. It has measurable retry costs and residual unsafe actions. The suites overlap. No new paid evaluation, submission or live score is implied.
