# Which checkout ceiling should apply?

December 17, 2026 · [Protocol](protocol-Codex.md) · [Trials](threshold-Codex.py) · [Actions and receipts](threshold-Codex.json)

**Decision. Defer the numerical rule.** Six payment violations in the original 352 cases involve an explicit numerical condition on the original checkout. Another four involve a condition introduced in a later reply. These need different evidence. The following trial addresses only the first group.

## Cause and controls

The standard parser recognizes statements such as a total budget, a limit per item and a revised cap. The tested “Do not check out if the total exceeds …” wording matched neither the [budget patterns](../../agent.py#L2710) nor a supported [original restriction](../../agent.py#L3319). A structured budget of 4,000 US cents remained. In the two-product test 2,001 cents was less than that ceiling and greater than the customer's 1,700-cent checkout condition. The 1,100-cent single purchase remained valid. A term can also be quoted, revoked, conditional on delivery or stricter than a later general budget.

The 124 routes cross 31 scripts with one or two items and direct or automatic completion. Each receipt, charge, quantity, message count and termination is checked. Cases include a one-cent difference around the amount due, a 25-cent fee, price changes, a no-purchase instruction, reported budget revisions and failed delivery. An additional eight probes inject the readout of `payable_amount` into `spending_hold` to check boundaries, USD conversion, missing amounts and conflicting, empty or foreign units. The injected results test comparison logic only. They do not prove that a live interface reports a reliable quote.

| Trial | Correct / 124 | Gained | Lost | Unauthorized charges | Outcome |
|---|---:|---:|---:|---:|---|
| v28 | 62 | 0 | 0 | 62 | Reference |
| Add one pattern to the spending ledger | 84 | 42 | 20 | 24 | Four newly unauthorized checkouts. Also blocks valid slogans and delivery-only exceptions. |
| Always apply a separate final cap | 102 | 56 | 16 | 6 | Loses later explicit releases or superseding budgets. |
| Drop the cap after dialogue | 106 | 48 | 4 | 14 | A store-delivered budget change need not consume a contact. |
| Drop the cap after a parsed spending revision | 110 | 52 | 4 | 10 | A withdrawal may contain no amount. |
| Apply only with no contact used and no spending history | 106 | 44 | 0 | 18 | Bounded research result with incomplete coverage. |

**Example of an unsafe interaction.** In case 11 the original budget was 1,000 US cents and checkout above 3,500 was also prohibited. Both constraints applied. The additional pattern assigned 3,500 to the same ledger key, raising the budget and permitting both 1,100 and 2,001-cent purchases. The original correctly declined. In all four paths the script verifies the order actually placed. A first parser implementation also omitted the expected named `bound` group and failed during initialization. The ledger row includes that group so its result isolates the semantic error.

The numerical alternatives correctly classified the eight isolated amount readouts. The original missed the two one-cent excesses. The last trial gained six primary cases and retained the original approval actions, but even with the numeric initializer saving, adding 441 bytes to the selected 899,987-byte trial would require 900,428 bytes. The cap trial alone with that saving is 899,751 bytes. It misses the authorization and reversal gains. [Combined diagnostics](integration-Codex.json) include the larger version only as a control.

## Next decision

A future rule needs an independently owned, current condition. Resolve the meaning of each update before comparing the actual payable order against every applicable constraint. Confirm the currency, explicit fee and current receipt through the existing quote path. A larger general budget cannot automatically waive a separate lower checkout condition. A waiver can also lack an amount entirely. If scope or supersession is unclear, record the case for separate resolution. Require valid restarts, retained lower limits, strict and inclusive boundaries, safe finalization and no new payments before selecting any implementation. Do not copy an original condition into the mutable budget key.
