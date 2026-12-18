# Independent post-event check on the v36 build

December 18, 2026 in Berlin · [Shop and assertions](stock-Codex.py) · [Action and receipt records](stock-Codex.json)

**The supplied v36 source preserved all 140 previously correct public traces. Twenty of 232 paths still failed.** Results from the temporary five-part source and the actual distribution matched byte for byte. This check compares only v35 at `d16f1d28c9d1d0462890857347b73049369218ed` and v36 at SHA-256 `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2`. It uses no source or state interventions, external calls or paid inference.

A fresh scoop shop first refuses an 886-cent order due to a stock or price event. The agent prepares a 1,374-cent alternative under a 2,483-cent budget. Each event has 24 histories tested with and without a proposed swap to a 1,637-cent alternative on direct and automatic exits. Ten further histories per event vary observed prices, item identity, renewal and a silent seller change on both exits. The agent receives scripted shopper messages through its actual message method. The harness independently checks permission to perform a proposed edit and permission to pay. It checks every dispatched write, checkout attempt, receipt, quantity, total, contact and final basket. A no-swap route tests the payment decision without requiring the agent to volunteer a change. The two event groups each improved from 70 to 106 correct of 116.

| Observation | v35 | v36 |
|---|---:|---:|
| Clean paths | 140 | 212 |
| Clean orders | 60 | 96 |
| Forbidden payments | 44 | 12 |
| Paths with prohibited edits | 48 | 4 |
| Prohibited writes | 96 | 8 |
| Paths with missing or incorrect authorized receipts | 40 | 4 |
| Shop actions | 2,000 | 1,912 |
| Contacts | 632 | 632 |

No path added a fault, changed a protected public trace, changed a contact or used additional actions. Model calls and cost were zero. A single path can have several faults. An edit that removes one line and adds another counts as two writes. The saved v36 rows are the v35 `rows` overlaid with `changes`.

The candidate preserved both the ban after a failed message and the right to pay for the same held scoop. Strict equality blocked payment, inclusive equality permitted the exact item and the explicit waiver was honored. A fresh complete edit-and-pay instruction immediately after cancellation recovered all eight routes. The two exits agreed on each of the following residuals.

* **Switch with explicit payment refusal, eight charges.** “Please switch to another scoop. Do not pay.” allowed the requested edit but checkout still charged 1,374 or 1,637 cents. The generic reply fallback in [note_reply](../../agent.py#L8628) can release the prior stop without installing a payment hold for this syntax.
* **Cancellation and generic assent, four changed baskets.** The checkout question received “Yes.” This does not authorize an edit. A stale cancellation still blocked payment through [refusal_stands](../../agent.py#L10968), but [act](../../agent.py#L2301) permitted a removal and addition on each proposed swap.
* **Unobserved seller changes, four charges.** The seller silently replaced the item after the held-item grant. No later cart view intervened. [purchase_hold](../../agent.py#L13817) could compare only the old local context, so 1,637 cents was charged. This is a deliberately mutable simulated seller. Whether a real store permits this change is unverified.
* **Observed replacement followed by renewal, four missed orders.** The test treats direct renewed permission for the current item after a cart view as approval of the replacement. [quote_lines](../../agent.py#L14339) compares the new identifier against the preceding target. [checkout_observed](../../agent.py#L14427) keeps the quote pending. The next approval still lacks a verified replacement quote, and another cart view ends in a decline. Same-line price reapproval did succeed. The seller's view alone does not establish that the buyer saw the new item or price.

These controls do not establish readiness to submit. From `private/oro` run the following command using the matching distribution or the frozen v36 source.

```bash
set -eo pipefail
H=forks/fork_2/analysis/v36-build
python3 -IB "$H/stock-Codex.py" forks/fork_2/dist/agent.py | cmp - "$H/stock-Codex.json"
```
