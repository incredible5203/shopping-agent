# Seller text and buyer renewal

December 18, 2026 · [Protocol](protocol-Codex.md) · [Trial code](authority-Codex.py) · [Variant hashes](authority-Codex.json)

Use Q for the payment-condition reader and R for a subsequent full renewal. They alter different decisions. Filtering store text cannot release a cancellation. A buyer's renewed instruction cannot remove an independent ceiling. All line references are to v35 commit `d16f1d28c9d1d0462890857347b73049369218ed`.

## Q. A store observation can impersonate a withdrawal

[read_budget](../../agent.py#L2483) installs `pay_term` independently of the ordinary spending ledger. [observe](../../agent.py#L4462) and [checkout_refused](../../agent.py#L14200) can both deliver text to [record_spending](../../agent.py#L2590). A balanced quotation is masked before checking for withdrawal. A missing closing quote or an unquoted sample following a seller's introduction can leave an apparent first-person withdrawal at a sentence boundary. That clears the term. The ordinary budget and fee arithmetic can still succeed, so the final conditional branch at [purchase_hold](../../agent.py#L13839) is skipped on either exit. A false positive in the opposite direction can hide a genuine replacement.

[Initial alternatives](relay-Codex.json) and [revised comparison](relay-revision-Codex.json) used both checkout routes. Scores count correct store outcomes including successful waivers.

| Alternative | Compass / 240 | Labels / 60 | New / 108 | Decision |
|---|---:|---:|---:|---|
| v35 and layout control | 228 | 48 | 78 | Twelve old labels still clear an active condition |
| Discard from first broad signal | 228 | 52 | 74 | Loses 12, 8 and 28 protected outcomes respectively |
| Split the remainder after a broken quote or introduction | 240 | 60 | 94 | Loses eight later valid instructions |
| Broken quote confined to a line | 240 | 52 | 94 | Misses unquoted narration |
| Narrow report cues alone | 228 | 56 | 86 | Misses open quotations |
| Both bounded rules | 240 | 60 | 102 | Selected, no loss or change to a clean trace |

In the withdrawal test only, remove an unquoted line tail introduced by “inscription/label/engraving reads as follows” or “vendor/seller sent this/an example” with the tested punctuation. Then apply the old balanced-quote mask. Limit a remaining opening quote to the end of its line. Preserve contractions, subsequent lines, raw spending clauses, ordinary observations and buyer delivery logic. This is a limited grammatical test. It cannot authenticate the speaker or resolve arbitrary mixed narration.

The [combined source](relay-joint-Codex.json) retained those results. [Older controls](seller-history-Codex.json) preserved 320/320 and 34/34, with 48 → 60 correct of 60 older label probes. The panels overlap. Four additional paths still pay when the report starts “This is the wording on the carton.” Two genuine waivers still decline because a quoted lower limit entered the ordinary ledger. Filtering the ledger as well would score 104/108, but [a separate check](ledger-Codex.json) uncovered two new prohibited charges on actual relayed lower budgets despite a net gain from 12 to 14 of 16. Keep that change out. A future ledger experiment must distinguish the buyer's real quoted limit from a product example and conserve both original and revised limits when interpretation fails.

## R. A genuine restart remains blocked

An order event leads to a paired ban at step five. A cancellation at step six writes `cancelled_order` in [note_reply](../../agent.py#L8682). The explicit instruction to edit and pay at step seven removes the mandate but fails the existing restart scope. [refusal_stands](../../agent.py#L10956) reads the cancellation before considering other refusals, so [purchase_hold](../../agent.py#L13805) and [finish](../../agent.py#L13974) still decline. In the [mirror experiment](restart-Codex.json) clearing only the cancellation recovered exactly one authorized item at 1,760 cents. Clearing the other stops alone or refreshing the quote still declined.

In the existing single-item, single-unit, delivered cancellation branch, record the next action number and [approval_context](../../agent.py#L10967) only for a linked prior stop with an order event, no active payment term, no process and no independent cart cancellation. Require the exact next action, identical observed basket, quote, units, fees, needs and duty triggers, a successfully delivered order reply, the prior stop, and an explicit, complete edit-and-pay instruction. Clear only `cancelled_order`. Existing refusal, edit, budget, approval, final proof and payment tests still apply. The renewal marker expires through its step comparison. No general purge of bans or refusals is allowed.

| Restart rule | Trivet / 240 | Mirror / 32 | Side effects |
|---|---:|---:|---|
| v35 | 188 | 26 | Eight and six valid restarts missed |
| Generic assent or full grant | 196 | 26 | Six new payments and eight changed protected traces |
| Contact number alone | 196 | 32 | Four changed diagnostic paths after an intervening action |
| Step alone | 196 | 32 | Tied on these probes, no independent context comparison |
| Step and matching context | 196 | 32 | No new failures or changed diagnostics |
| S alone | 232 | 26 | Still respects the cancellation |
| R and S, or all five components | 240 | 32 | Both causes removed on these paths |

The [joint checks](restart-joint-Codex.json) exclude eight observations involving a previous quote, different line, later step or intervening contact from the 32 graded examples. Generic assent failed on “Yes”, “go ahead” and a strict limit. A contact count cannot bound non-message actions. Choose the context check even though step-only tied on this store. It is still limited to observed state. Silent substitutions and later explicit reapproval require the separate [stock study](stock-results-Codex.md). Revert Q or R by regenerating `rsec` or `qsec` respectively. R alone never clears a charge limit.
