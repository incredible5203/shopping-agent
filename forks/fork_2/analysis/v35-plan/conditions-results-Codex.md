# Which message may change a price condition?

December 18, 2026 · [Protocol](protocol-Codex.md) · [Trial code](conditions-Codex.py) · [Manifest](experiments-Codex.json) · [Frozen source](../../agent_v34.py)

## First divergence across sources

A buyer condition is a pair consisting of a value in cents and a flag for strict comparison. [read_budget](../../agent_v34.py#L2480) can derive one from the brief. [note_reply](../../agent_v34.py#L8636) snapshots it, passes the reply to [record_spending](../../agent_v34.py#L2587) and only afterwards computes delivery, question purpose and scope. The generic cleanup can remove a term while processing a ban, even if a separate branch then sets `mandate='stop'`. A later payment-only grant releases the mandate. [purchase_hold](../../agent_v34.py#L13826) first checks the spending ledger, then the independent condition when present. A still-valid general budget of 3,500 does not enforce a separate requirement of less than 1,158.

The [fixture](limits-Codex.py) stages an actual rejection, a held pitcher for 1,158, buyer answers and a proposed payment or replacement. The replacement can cost 954 or 1,932. The recording includes the active condition and mandate after every answer. A real authorization to waive a ceiling must still allow the sale. The 52 changed-cart probes independently compare observed and hidden item replacements, same-price substitutions, price changes, a failed write and subsequent renewed instructions. Each grade includes the actual receipt and terminal call.

| Change on the same inputs | Amount and swap, 36 | Intervening replies, 16 | Renewals and revisions, 46 | Changed cart, 52 |
|---|---:|---:|---:|---:|
| v34 | 12 | 2 | 16 | 36 |
| Save on prohibition alone or payment-only grant alone | 12 | 2 | 16 | 36 |
| Save on both | 24 | 10 | 34 | 36 |
| A, both plus narrow intervening replies | 24 | 12 | 36 | 36 |
| Cart snapshot alone | 18 | 4 | 16 | 42 |
| Snapshot and A | 36 | 14 | 36 | 42 |
| [Selected five changes](limits-final-Codex.json) | 24 | 16 | 38 | 36 |

[The isolated comparison](limits-Codex.json) shows why the two boundaries are necessary. Restoring a tuple on renewal cannot recover an absent value. Restoring it only on a ban lets the later grant clear it. A preserves an existing term on a direct supported order turn after a recorded event, only if no replacement was installed and the resulting state is held or stopped, or the message is a supported preference or current-item payment grant. It adds 383 bytes. It never sets an amount from the test script, grants an edit or opens payment by itself. Protecting all terms indefinitely lost two extended successes and ten genuine releases in the new panel.

**Why the pay-only snapshot remains separate.** A new `keep` state with a check against [approval_context](../../agent_v34.py#L10957) prevents a forced switch. That context covers the current cart mark, quote, units, needs, conditional events and fee parts. Alone it introduces three ceiling breaches when the other proposal costs 954. It pays the requested but unaffordable 1,158 instead. Adding A repairs all 36 boundary cases and improves [earlier stock panels](bound-old-Codex.json) to 484/548 and 216/270. The [fresh dispatch comparisons](bound-stock-Codex.json) also improve. These gains warrant further work. Ten changed-cart cases remain unresolved, including an unseen substitution. A second owner of the mandate would also change the empty-state transition on which the later payment-veto protection depends. The snapshot experiment does not establish safety with that protection. Do not combine those changes without a separate transition table and whole-source test.

**Specific residuals on the selected source.** Four histories each fail on direct and automatic exits. A new “Not yet” after pay-only permission removes the term. A complete order grant without a waiver clears it. An intervening longer preference clears it. An explicit reduction from 1,250 to less than 1,158 is initially installed, but the next ban after that compound instruction misses the narrow dialogue history and clears it. Each pays 1,158. The remaining twelve failures in the 36-case panel involve the proposed cart change. The independent ceiling check prevents the 18 earlier numeric violations there. It cannot itself prohibit an edit.

## Quoted shop observations

A refusal can enter [checkout_refused](../../agent_v34.py#L14190) and then [observe and take_note](../../agent_v34.py#L4459). Ordinary observations can reach the same reader through the main loop. A sentence inside a label can match the expression for a replacement. A complete store note such as an engraved budget instruction in double quotes therefore used to authorize the 1,873-cent alternative despite a strict ceiling of 1,873. Subsequent comparison is skipped when the condition disappears.

The [relay experiment](relay-Codex.py) repeats the original 320 cases and 34 holdouts. It adds 60 paths using two exits, ordinary notes and refusals, four styles of quotation, genuine revisions beside quotations, withdrawal, negation, incomplete quotations and descriptive text. The first fixed-price assertion failed on the conditional standalone note. The earlier product remains available for 1,319, below the newly recorded 1,800 limit. The corrected test requires that specific lower receipt and amount on both exits, on every source. A stock refusal makes the original item unavailable. The older grade remains intact.

| Treatment | Original, 320 | Holdout, 34 | New, 60 | Earlier successes lost on new rows |
|---|---:|---:|---:|---:|
| Frozen and layout control | 320 | 32 | 28 | 0 |
| Suppress every non-buyer release | 320 | 26 | 44 | 16 |
| Ignore the full message if it contains straight double or curly quotation marks | 320 | 34 | 36 | 12 |
| Q, ignore balanced quoted spans only in the release test | 320 | 34 | 48 | 0 |

[Isolated](relay-Codex.json) and [combined](relay-final-Codex.json) Q agree on these outcomes. The 76-byte change leaves the original message available to the spending ledger, stock reader, observation and quote refresh. The grant test still cannot prove who wrote a sentence. An unclosed quotation, an unquoted label and an example attributed to a vendor still cause payment on four routes each. Treat this as a limited correction for the tested quotations. It does not authenticate a relayed waiver or sanitize the separate ledger. Test authority and affordability independently before extending it.
