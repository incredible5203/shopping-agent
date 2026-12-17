# A budget revision can disappear or lift another limit

December 17, 2026 · [Protocol](budget-protocol-Codex.md) · [Trial code](budget-Codex.py) · [Trajectories and orders](budget-Codex.json)

**Exclude all five revisions.** Every trial corrected the two integrated reductions. Each also lost valid behavior on separate paths. Four exceeded the source limit even without the proposed stock and choice changes.

## Where the error starts

1. [Interview.note_reply](../../agent_v32.py#L8622) sends a delivered answer to [Request.record_spending](../../agent_v32.py#L2587) before identifying the direct response envelope, question type or purpose. The reader also receives the brief, store notes and checkout refusals. The modal grammar allows “can only spend” and misses “can now spend”. When the buyer cuts the total from 4,000 to 1,000 US cents in that form, the old total survives. A real two-item cart then checks out for 2,401 simulated cents on both direct and automatic exits. A new search or a better model paraphrase cannot fix the surviving ledger entry.
2. The same reader can clear `pay_term` before it parses a number. The prior independent checkout condition can disappear on a raise, another ordinary answer, or a seller message. [Updating the total ledger](../../agent_v32.py#L2679) changes the amount used for candidate selection and approval checks. It is not authority to change the separate term.
3. [Ending.purchase_hold](../../agent_v32.py#L13817) compares the refreshed payable against both controls if they survive. The direct and automatic exits agree when the correct limit reaches them. The identical 2,001-cent basket can correctly sell after a true raise or require refusal after the same raise with a separate 2,000-cent condition. A blanket hold would lose the former. [Joint stock tests](cross-results-Codex.md) isolate a separate loss at the store boundary.

## Adverse comparisons

Each table cell reports correct paths, lost control successes and unsafe payments, in that order. Each panel contains both exits. The 52 original paths reproduce the [earlier ledger oracle](../v32-plan/basket-limit-Codex.json). The 32 fresh paths vary earlier consent, delivery, seller text, literal contexts, amount boundaries and intervening preferences. The 24 integrated paths exercise the original shopper and basket rather than only the direct ledger fixture.

| Reader | UTF-8 bytes | Original 52 | Fresh 32 | Integrated 24 |
|---|---:|---|---|---|
| v32 | 899,817 | 40 / 0 / 6 | 18 / 0 / 14 | 16 / 0 / 2 |
| General modal | 899,825 | 30 / 22 / 20 | 22 / 10 / 6 | 18 / 0 / 0 |
| Anchored sentence | 900,010 | 42 / 10 / 10 | 22 / 10 / 6 | 18 / 0 / 0 |
| Preserve term on revision | 900,050 | 44 / 8 / 8 | 26 / 6 / 2 | 18 / 0 / 0 |
| Context, reductions only | 900,553 | 44 / 2 / 0 | 28 / 2 / 2 | 18 / 0 / 0 |
| Context, both directions | 900,521 | 50 / 2 / 2 | 28 / 2 / 4 | 18 / 0 / 0 |
| REOP | 899,995 | 40 / 0 / 6 | 18 / 0 / 14 | 16 / 0 / 2 |

R, ROP and REOP exactly reproduced all 108 v32 records, including the failures. The tests retain item identifiers, ordered quantity, simulated charge, contact text, actions, attempts, terminal state and, on direct probes, the amount history. Failures belong to these specific scenarios. There was no live financial transaction.

**A one-way revision can be too restrictive.** After a cut, an explicit increase to 3,000 can make the 2,001 basket affordable. Retaining the smaller cap lost both exits. The context filter also missed a reduction after “Yes, proceed.” Both new variants still paid 2,001 in those two paths.

**A two-way revision can be too permissive.** In `prior cap and neutral` the buyer raises the 1,000 total to 3,000. The separate 2,000 term initially survives. “No preference.” erases it on the next answer. Both exits pay 2,001 incorrectly. A fresh “Either color works.” reproduced this fault. Enforcing the term only at the turn that changes the total is insufficient.

## Required next trial

Separate three decisions. Authenticate the source and purpose of the answer before interpreting a change. Apply each change only to its unit and owner, preserving strictness and the separate buyer condition through unrelated messages. Resolve any true withdrawal and replacement together before using the latest payable. Test cuts, subsequent raises, no-op answers, a narrower new condition, explicit waiver, blocked edits, reapproval, stale fees, mixed currencies and per-item limits independently and across both exits. Keep unambiguous budget changes available for search and retain the current rejection of unverifiable payments. Require all earlier correct receipts and refusals, correct actions on fresh contrasts, no increased protected work, explicit price-boundary evidence and a separate size demonstration before including an update. Revert each reader independently if one control fails.
