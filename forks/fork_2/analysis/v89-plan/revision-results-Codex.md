# A change of product after approval

**Keep the product-change correction separate from the two changes in `joint89`.** The preferred combination has the same 800 records as frozen v88 in these tests. The narrow revision trial prevents 280 unauthorized payments with every prior success intact. The combined diagnostic `three89` matches it record for record here and takes 900,320 bytes. The revision trial still allows a payment after a bare waiver, a later literal response or an exposed fee after an approval and then an arrival question. These failures also exist in the control. Reconcile approval, price and literal context before expanding the rule.

## Where the old authorization survives

In the [lighting replay](revision-Codex.json.xz), one desk lamp costs 281 cents and the order fee is 17. The buyer asks for sign-off and sets a ceiling of 298. After “Please pay now.” the buyer says “Please use the copper desk lamp instead. Wait for my approval.” The shop receives the copper lamp as requested. Frozen v88 pays 298 without the new consent. If the buyer next asks about delivery, later approves the lamp, and the shop shows the fee rising by one cent, v88 pays 299. Inspect `immediate/explicit-stop/single/direct/check out` and `immediate/explicit-arrival-fee/single/direct/check out`.

1. In frozen v88, `send` (7872) routes the message to `note_reply` (7895). The actor, delivery and question checks run before permission handling. The first grant releases `mandate` and retains `pay_term=(298, False)` through the direct-grant rule (8059–8064).
2. On the second message `note_reply` first snapshots the ceiling as `active`. `record_spending` (2374–2379) clears the live term for an ordinary new reply. This new sentence matches neither the limited preference grammar nor a bare payment veto. Nothing renews the hold or restores the ceiling. The ETA continuation (8179–8190) also lacks either a standing hold or an immediately preceding marker.
3. `purchase_hold` (12874 onward) checks the observable total and line validity. In this example both the conditional amount check and the final check for an active hold (12932) have lost the necessary inputs. A correct replacement SKU cannot establish the buyer's consent. Explicit checkout and `finish` expose the same error.
4. An unrelated later cancellation sets `cancelled_order` (7989), which `refusal_stands` (10231) consults. The cart dispatcher separately checks `cart_pause`. The latter requires a first-turn hold or an adjacent edit resumption (7993). A cancellation after a changed item satisfies neither test. All four main arms withhold payment but dispatch edits in those eight visits. A fix to payment authority alone cannot protect the cart.

The [revision trial](revision-trial-Codex.py) records a first-turn direct grant on an order question with an existing priced approval requirement. The following reply must be direct, on the same kind of question, with an unchanged active amount and no scheduled process or event. It matches the complete product revision, including an escaped item name, one descriptor, “instead”, and a separate or joined approval requirement. It restores the hold and original amount and records the existing delivery marker. This lets a factual question retain the pending decision and allows a later fresh grant to recover the price. It does not introduce a positive grant.

The previous [literal controls](../v88-plan/revision-Codex.json) explain the restricted wording. Looking for a substring lost 56 valid outcomes. Even matching an entire final clause and restoring the cap lost 16, because the exact same words could be supplied as printing text. Adjacency after a direct first grant excludes the intervening declarations sampled here. It cannot replace a general literal-content classifier.

## Paired effects

The [buyer policy](revision-policy-Codex.md) separates authority, edits, payment and receipts. The [runner](revision-Codex.py) first verifies the 152 earlier museum records against the v88 control. It then changes product IDs, prices, titles, fee, extraction and buyer histories while retaining the instrumented pressroom transport. The 648 lighting cases cover a single lamp and a linked lamp with four compatible shades, absolute and incremental edits, split and shared endings, full and sparse detail, tight and open step budgets, both ceiling verbs and both ending routes. Some factors travel together in the two profiles. They do not establish independent effects for each factor.

| Source | Bytes | Museum passes / 152 | Lighting passes / 648 | Unauthorized payments across both | Valid purchases across both | Unauthorized edits |
|---|---:|---:|---:|---:|---:|---:|
| v88 | 899,075 | 96 | 296 | 400 | 376 | 8 |
| `joint89` | 899,692 | 96 | 296 | 400 | 376 | 8 |
| `revision` | 899,703 | 152 | 520 | 120 | 376 | 8 |
| `three89` diagnostic | 900,320 | 152 | 520 | 120 | 376 | 8 |

[Scores and source hashes](revision-Codex.json) include changes against v88 and an additional comparison of the oversized combination against `joint89`. Only originally forbidden payments changed the outcome. All previous passes retain their action sequences. Contacts, reads, steps, local inference requests, all attempted and accepted writes and final cart contents match the control in every paired record. The test supplies the correct target SKU. It cannot establish that the agent will discover or choose the correct replacement on its own.

| Lighting histories | v88 | Revision | Remaining failures |
|---|---:|---:|---|
| Immediate change, three earlier grant forms | 48/144 | 144/144 | None observed, including a one-cent fee increase after fresh consent |
| Changed wording | 0/56 | 32/56 | Multiword descriptors, another selection verb and an alternate instruction to confirm |
| Later messages | 136/288 | 232/288 | 48 forbidden payments and eight cancellations with edits |
| Literal, reported, seller, failed and non-order questions | 104/104 | 104/104 | None observed. All recorded fields are identical |
| Other grant sources, later changes and same-turn approval | 8/56 | 8/56 | A named buyer, a different or failed first approval, a delayed change and a fee increase after a combined grant |

The 48 later forbidden payments split into 24 bare-waiver histories with or without a delivery question, eight approvals followed by a delivery question and a higher fee, and 16 declarations that the next message is literal text. The 120 remaining forbidden payments and eight cart errors all predate the narrow trial. These are counts of controlled cases. The matrix oversamples known weaknesses.

## Why keeping the old cap forever fails

The [continuation experiment](revision-adjacent-Codex.py) uses 136 overlapping lighting cases and 104 additional histories. Do not add these 240 to the primary denominator. The [continuation records](revision-adjacent-Codex.json.xz) include repeated questions, intervening failed or seller messages, a waiver supplied as literal text, a later renewed order and a stricter new cap.

| Trial | Passes / 240 | Unauthorized payments | Clean purchases | Lost prior passes |
|---|---:|---:|---:|---:|
| v88 | 104 | 128 | 96 | 0 |
| Revision alone | 120 | 112 | 96 | 0 |
| Restore the old amount whenever absent | 128 | 56 | 48 | 48 |
| Separate a declared literal, a waiver and an approved quote | 216 | 16 | 96 | 0 |

An unconditional restore treats a valid waiver as temporary. The six affected waiver-and-grant histories each lose eight purchases. Reject this alternative. The [bounded diagnostic](revision-adjacent-Codex.json) keeps payment pending when the buyer lifts only the ceiling. It consumes one explicitly declared literal reply, ignores a failed delivery or seller before that reply, and preserves a confirmed amount across adjacent arrival questions. It adds 96 correct results over the narrow revision without extra actions or lost passes. At 900,709 bytes it remains a diagnostic. Its 24 failures are eight other literal declarations, eight subsequent product changes and eight cancellations with unauthorized edits. The trial does not exhaustively protect a literal cancellation from other readers.

## Implementation order and rollback

1. **Determine the source of each utterance once.** Before spending or cancellation parsing, carry the originating question, actual speaker, delivery result and any pending count of replies reserved for a literal field. Decrement that count only for eligible delivered buyer content. A claimed seller, contradictory identities, an echo and a transport error cannot confirm a purchase. Test repeated declarations, a second literal, a failed or seller message between literals and an actual command after the last literal.
2. **Track what changed.** Let the model suggest an item, variant and source span. Check them against the active request, observed offer and destination. Use `take_heard`, `take_changes`, `grounded_needs` and `check_heard` (8226–8293) for grounded changes. Tie a material revision to the item, units and dependencies. Expire the affected approval even if the price is unchanged. Preserve unrelated lines. A repeated description of the same selection needs an independent equivalence test.
3. **Keep the decision and the amount separate.** A wait requires new approval. A price waiver removes only its own condition. A factual follow-up after approval should retain the amount without asking again. Recheck `approval_context` (10241), current line identities, fees and final payable total after each visible revision. A stale historical amount cannot revive a withdrawn limit. Treat a full cancellation as a separate pre-dispatch veto on both cart and payment, including after a change or an informational turn.
4. **Gate the combined change.** Re-run both panels plus scheduled disclosure, changes after a store event, prefilled carts, rejected alternatives, second material revisions, unrelated edits and combined explicit grants. Retain all original action-level successes and reject new unauthorized effects, stale-cap misses, lost contacts or step overruns. Revert the new state producer and all readers of that state together on a regression. The current two-turn grammar and the larger continuation trial remain research evidence.

From `private/oro`, use Python 3.12.15. The first loop checks the archived evidence. The second runs the agents and compares the saved outputs.

```sh
D=forks/fork_2/analysis/v89-plan
out=$(mktemp -d)
for suite in revision revision-adjacent
do
    python3 -IB "$D/$suite-Codex.py" --archive
done
for suite in revision revision-adjacent
do
    python3 -IB "$D/$suite-Codex.py" "$out"
    cmp "$D/$suite-Codex.json" "$out/$suite-Codex.json"
    cmp "$D/$suite-Codex.json.xz" "$out/$suite-Codex.json.xz"
done
```
