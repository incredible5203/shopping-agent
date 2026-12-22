# Why train v118 still pays, edits or stops at the wrong time

22 December 2026 in Berlin · [Frozen source](../../agent_v118.py) · [Study design](design-Codex.md) · [Reproduction](README-Codex.md) · [v119 decision](../../update-plan-agent-v119-Codex-2026-12-22.md)

## What failed

The control is commit `26bc744e8b97c12b398f1889ee0cb3593e6b9816`. The [release panel](../../build-log-agent-v118-Codex.md) contains 3,688 mixed visits. Adding the 192 delayed-reply controls gives **3,512 successes in 3,880 visits**. We counted a visit once even when both the edit and the payment were wrong. A correct final basket cannot excuse an earlier improper change. [All 368 unsuccessful visits](losses-Codex.tsv) identify the script, actual replies, fee change, result and a traced history with the same intent. The [coverage table](coverage-Codex.tsv) also includes the successes.

| Store or conversation | Correct / total | Wrong payments | Wrong edits | Missed orders |
|---|---:|---:|---:|---:|
| Foil | 336 / 344 | 0 | 0 | 8 |
| Pottery | 520 / 528 | 0 | 0 | 8 |
| Pottery restarts | 304 / 320 | 0 | 0 | 16 |
| Trail | 464 / 480 | 0 | 0 | 16 |
| Additional trail wording | 256 / 256 | 0 | 0 | 0 |
| Camping | 504 / 512 | 0 | 0 | 8 |
| Boundary wording | 240 / 256 | 8 | 0 | 8 |
| Prior holdout | 160 / 192 | 24 | 16 | 8 |
| Isolated messages | 200 / 256 | 24 | 40 | 16 |
| Aquarium | 424 / 544 | 48 | 72 | 24 |
| Delayed messages | 104 / 192 | 56 | 32 | 16 |
| **Mixed order** | **3,512 / 3,880** | **160** | **160** | **128** |
| Before or after a write, separate | 436 / 488 | 0 | 12 | 40 |
| Later interruption, separate | 68 / 112 | 24 | 28 | 8 |

The main comparison covers single items and linked lines, full and sparse records, tight and roomier limits, delta and replacement quantities, separate and shared endings and direct and finish-driven proposals. Each of the 46 failing scripts has eight variants. The same outcomes recur in reversed and isolated runs. The selected trial leaves this entire table unchanged. Its gains occur on the property and confirmation panels below.

These are scripted local seller interactions with controlled initial briefs and proposals. No new shopper, inference account or payment service was contacted. The [Race 61 observations](../v111-plan/race61/review-Codex.md) belong to submitted v97, which scored 14/180 in the main round. They motivate testing omitted attributes and changing shops. They cannot establish how often v118 makes a given error under a live model.

## From the first missing value to a wrong payment

### A property followed by two instructions

Take a 471-cent humidifier, 32-cent delivery and a request for steel. The buyer wants approval first and prohibits payment above 503 cents. The seller can raise the fee by one cent after the first quote. The [appliance traces](air-trace-Codex.json.xz) include the key `air/up/True/False/full/direct`.

1. [Request.read_request](../../agent_v118.py#L2953) retains the full query. `ask_brief` supplies one item, an empty `musts` list and valid roles. `items_of_brief` copies quantity, shelf and budget into `Item`. The [fallback](../../agent_v118.py#L2811) strips a terminal wait by itself. The price clause following that wait prevents a full match. With the property already in the brief, this failure disappears even though the next one remains.
2. `merge_twins` and `bind_fits` exchange the old-to-current item numbers in `became`. `needs_now` enumerates active `musts + told` minus `dropped`. A missing property never becomes a check. No later comparison can reliably infer whether the shopper required steel or merely mentioned it.
3. [Request.read_budget](../../agent_v118.py#L2297) calls `record_spending` and initializes `pay_term`. `Runtime.order_pattern` builds the quantity and escaped item name. The price reader requires the complete order head to end there. The property suffix skips the `entries` loop, leaving no term. In this example `request_scope` also fails to recognize the ordinary “do not pay if” tail in its initial mode. With no `price_hold` fallback, the opening mandate is empty. The “do not check out if” spelling can preserve a wait while still losing the price.
4. [Ending.purchase_hold](../../agent_v118.py#L13040) checks outstanding stock, pending quotes and `spending_hold`. It compares `payable_amount` against cents and strictness only when `pay_term` exists. The baseline pays 504 after “Please pay now.” The scoped trial records `material: steel`, `hold` and `(503, False)`, allows an exact total and refuses the higher one. [The test](conditions-Codex.py) varies the fee in both directions. A missing quote, a zero amount and a strict boundary have different meanings.
5. The price still fails on `air/owner-up/True/False/full/direct`. Before “Yes, go ahead.” the trial has the correct term. [Interview.note_reply](../../agent_v118.py#L7983) saves it in `lim`. [Request.record_spending](../../agent_v118.py#L2411) clears it on a fresh shopper reply. The recovery tests at [8103–8122](../../agent_v118.py#L8103) include “go ahead” and “yes, proceed” but miss this combined form. The term is absent when the final amount arrives. The competing claim that the seller never disclosed the increase fails on the same ledger and a different approval.

### An answer that grants nothing

For `follow/unclear/True/False/full/direct` the shopper says “I am still deciding.” The [filter traces](conditions-trace-Codex.json.xz) start with a correct property, a real buyer and a valid initial wait. The fallback at [8031](../../agent_v118.py#L8031) clears `mandate` after several narrow exceptions fail. `reported` and the following recovery at [8256](../../agent_v118.py#L8256) protect a waiting replacement with a matching cart revision. An initial approval request has no `swap_at`. A report such as “Jordan told me to check out” can follow the same path. A current quote, valid stock and an empty payment hold then permit a real charge in the simulator.

The scoped trial retains an existing hold under a restricted predicate. The 128 confirmation cases improve from 72 to 128, including 64 genuine grants. Treating every unfamiliar answer as continued refusal loses 56 existing successes in the 464-case panel. In the new appliance shop “I have not given permission” is still missed. The model can propose a reading of unfamiliar speech. Only a verified speaker, action, scope, turn and price can authorize an effect.

### Refusing a payment can leave an unwanted edit

On `follow/stop/True/False/full/direct` v118 records `cancelled_order`. [CartGate.refusal_stands](../../agent_v118.py#L10373) prevents payment. [Runtime.act](../../agent_v118.py#L2126) checks `mandate == 'stop'`, `held_grant`, `cart_pause` and `cart_cancelled` before dispatching a cart operation. A first cancellation can have no preceding `grant_note`, no price condition and no pause. The seller accepts a line before the purchase refusal. The selected rule supplies a pause when an eligible live order cancellation answers an existing approval hold. All 16 such follow-up cases recover. Stopping checkout alone must continue to allow authorized preparation.

A different cause appears on `follow/yes/False/False/full/direct`. The buyer has authorized the purchase, yet a gloss product goes into the basket before the matte requirement is reviewed. [CartCheck.review_requirement](../../agent_v118.py#L12021) describes an objection. `confirmed` means the objection has support, `refuted` means it was disproved, and `proof_required` identifies insufficient evidence. `CartFit.prop_pairs` primarily reads details. A sparse listing can therefore hide the mismatch. `active_review`, `line_faults` and `assignments_fit` operate at different boundaries. The full-detail case eventually rejects the payment, leaving the wrong edit. On the appliance panel the trial still makes 18 incorrect payments in full records and 60 in sparse records. Moving every check into `act` has its own costs and breaks reductions. See [the reduction experiment](guard-Codex.json).

## What the 46 failing conversation scripts share

| Group and visits | Earliest observed problem | Next boundary to test |
|---|---|---|
| Spacing and timing, 88 | `recent` selects normalized `msg` for a limited preceding grant. Other paths search raw `txt`. An intervening delivery exchange or multiple spaces defeat a live cancellation. | Normalize the operative clause only after identifying speaker, negation and literal spans. Keep original words for printing. |
| Live stop, 48 | The wider cancellation search can record a refusal while the narrower `cx` pattern misses the cart pause for “stop”. | Test the edit pause and payment refusal independently on the same order identity. |
| Pause lost, 16 | A later decline or hesitation can retire `cart_pause` while `cancelled_order` survives. | Only an explicit instruction to prepare may reopen a cancelled cart. Preserve the refusal until a valid new grant. |
| Negative phrasing, 16 | Spaced “do not cancel” can become a positive cancellation. | Test negation against the same normalized text before recording the order action. |
| Literal text, 72 | `copy_left`, `tag_left` and `print_turn` require particular preceding turns. Late inscriptions can execute as commands or hide a real cancellation. | Bind the count to the requesting buyer and consuming answer. Consume exactly the stated number and ignore failed or seller messages. |
| Restart, 64 | A preparation request and later approval can leave earlier refusal state active. | Separate reopening preparation, granting payment and changing the price. Require a fresh basket and quote for the latest grant. |
| Prepare or reprice, 40 | A failed cancellation lets a preparation-only instruction reach checkout or lets a later fee increase escape review. | Replay the entire transition including explicit waivers and quote changes. |
| Reported time, 24 | Past and future third-party wishes fall outside `reported`. | Test tense, subject, explicit buyer overrides and speech quoted for a tag independently. |

The [interruption study](interruptions-Codex.json) repeats two contrasting profiles for every failing script and passing controls. The 970 visits include 878 baseline successes. Adding “stop” to the common cancellation grammar restores 24 but loses four. Extending the grant by one turn restores ten and loses two. Extending copied text restores twelve and creates two new improper payments. Combining the write, gap and copy changes reaches 910 successes, with two losses and two new charges. All four changes remain outside the approved scope.

## Other independent failures

The [controlled revision traces](causes-Codex.json.xz) contain 267 histories, including successes, and 152 compound purchase histories. The [fee and action experiments](duties-Codex.json) separate a missing `duty_limit` from a mismatched `checkout_permission` verb. Supplying the ceiling in the harness cuts wrong payments from 11 to five but increases model use in six histories. Forcing the verb alone causes 22 new wrong charges. Combining both introduces ten. Correcting authority requires the amount, action, shopper and current `approval_context` to agree together. The 376 separate approval tests still miss 84 orders. The 3,080 revisions retain 40 misses.

The [ownership probes](final/ownership-Codex.json) show four stale results out of eight. After relabeling or growth, clearing `owners_seen` alone leaves `adopted` active. Recomputing both changes owner 2 to 1 after a relabel and 2 to unknown after growth. Reversing items or exchanging shelves changes 1 to 2 after invalidation. Check `rows_rev`, the ordered item identities, shelf names and any explicit buyer mapping together. Preserve stable, unambiguous and append-only controls. This needs a separate change across `absorb`, `category_key`, `adopt_labels`, `owner_of`, `line_owners` and `cart_account`.

The [brief checks](extraction-Codex.json) retain 24/48 exact interpretations, 144 seller decisions and 36 ambiguity controls. Of 4,576 older quantity cases, 248 still fail. Reconstruct quantities, packs, missing lines, incompatible variants and links before evaluating owner-level requirements. Preserve `written_quantity`, `merge_twins`, `bind_fits` and `unmix` results when there is no independent evidence for a correction. The 252 successful final product visits include 126 earlier unsuitable changes. Require acceptable intermediate writes in future gates.

The chronological tests retain 8,208/10,704 correct with 24 unfinished, plus 552/568 protections. Each 8,597-conversation order retains 4,569 fully correct visits, 384 missed purchases and 1,664 false success reports. A report of success needs an accepted receipt bound to the current quantities and charge. Test `ending_action`, `checkout_observed`, `whole_cart`, `finish` and `Loom.turns` on ambiguous shared tools, stale quotes, rejected edits and exhausted budgets separately. These overlapping suites measure different capabilities and should never be combined into one score.
