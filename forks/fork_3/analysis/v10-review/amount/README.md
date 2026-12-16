# First checkout and cart charges

**Confirmed on public synthetic contracts.** V10 sometimes turns irrelevant metadata into a purchase veto and sometimes treats a percentage as cash or misses an actual bill. The three outcomes share a cause. The initial trigger and the subsequent arithmetic use different field tests, and neither establishes each field's role in this store. These tests establish no attribution to any protected D43 outcome.

## Evidence

Run `python3 -I -B forks/fork_3/analysis/v10-review/amount/probe.py` from the private repository. [Probe](probe.py) verifies both isolated checkout hashes and the [public fake client](../../v10-build/d30/probes.py). [Results](evidence.json) include contracts, return lines from tracing, reasons, invoices and calls. Every traced wire matched a separate run without tracing or preliminary fault checks. No external inference, orders or agent edits.

The fixture supplies Cairn's plan, roles and one available $12 lamp. Search and cart actions run through `run_calls`. Four routes exercise flat and array writes with native finish, a flat write followed by a cart read and native finish, and a flat write followed by an explicit order request with finish if needed. Each of 13 contracts has a cap at the correct payable and a lower cap. Routes repeat the same contracts. They do not measure prevalence, discovery, autonomous planning, retries or race performance.

| Agent or input | Purchased at exact cap / 52 | Declined below payable / 52 |
| --- | ---: | ---: |
| V9 | 44 | 40 |
| V10 | 20 | 44 |
| V10 given an equivalent, simpler response | 52 | 52 |

The third row varies the mock response alone, keeping the tool descriptions fixed. It removes explicitly irrelevant fields, uses the equivalent monetary field or moves the same billed amounts to the top level. These are counterfactual controls. No parser patch was tested.

### Why valid purchases disappear

V9 `fresh_evidence` (9256–9261) skips invoicing before an incident. V10 (9277–9286) runs `read_bill` on both writes and reads. It stores a provisional invoice at 9367 before validation. Early returns then leave a nonempty invoice without a matching receipt. `checkout_risks` (9585–9586) reports “verify the current cart charges.” `act` (5694–5707) blocks the order after rechecking. `finish` can still send a decline (12700–12711).

| Changed response only | V10 result at the exact cap | Source lines |
| --- | --- | --- |
| An accessory list beside priced lines, packing notes beside unpriced lines, or an accessory list beside a real $15 bill | A second list of objects is enough to start invoicing and reject the tables. | 9346–9354, 9374–9376 |
| Dispatch label `shipping="today"` or flag `tax_included=true` | Fee detection attempts to read a nonnumeric amount. | 9348, 9433–9442 |
| Warehouse software `revision="winter"` | A release label fails integer quote validation. | 9355–9369 |
| `total_usd=12` when the planner unit is “US dollars” | Literal suffix matching rejects the same explicitly documented denomination. | 9418–9429 |
| Already included `tax_rate=0.07` | A complete invoice wrongly says $12.07. The budget check blocks it. | 9433–9453, 9475–9484, 9510–9516 |

These eight contracts switched from purchase to decline on all four routes, giving 32 losses. Two other contracts gained eight at-cap purchases from recognizing discounts. A correct action can mask an incorrect amount.

### Why removing the veto is unsafe

- A 5% discount on $12 yields $11.40. V10 reads `discount_percent=5` as a $5 deduction and sends the order at a cap of $11. V9 declines. These four new overages persist across all routes. The separate $5 cash discount genuinely yields $7. V10 correctly buys at $7 and declines at $6.
- With no repeated line price, `billing={handling_fee:3, grand_total:15}` escapes the trigger at 9353–9354. The nested parser at 9387–9399 never runs. Both agents order at $14. Repeating the $12 price or flattening the same charges lets V10 withhold all four overages. V10 also correctly treats `total_items=1` as a count.
- Four additional controls at a $15 cap require a current consistent USD quote. V9 sends all four orders. V10 withholds all four for conflicting currency, a stale quote, contradictory arithmetic or a pending mandatory fee.

## Repair and acceptance criteria

1. Bind the operation, response path and documented field role before applying arithmetic. Use one traversal for both detection and extraction, covering line tables, summaries, nested charges and explicitly binding totals. Reconcile actual lines to the held SKU, variant and quantity. Exclude a secondary table only with evidence that it is outside the cart. Keep ambiguous competing rows unresolved.
2. Distinguish cash, percentage, rate, included charges, flags, counts and unrelated revisions. Resolve currency and scale from grounded evidence. Apply a rate once only with an established base, applicability and rounding rule or a matching binding total. Require exact minor-unit arithmetic and consistency among extensions, adjustments, subtotal and final payable.
3. Build the candidate receipt locally. Publish a verified receipt, a price-only state justified by the contract, or an explicit unresolved-charge state. Keep declared but unresolved charges blocking. Invalidate stale evidence and consent on relevant changes. Reserve a bounded current read and reapproval where available. Do not retain an old payable after an ambiguous revision or treat uncertainty as proof of no fit.
4. Require the raw forms to match the controls in payable and terminal action. Keep the four withholding controls. Add multi-line, quantity, conflicting table, superseded revision, stockout, refusal and consent variants. Recheck all historical suites, real-order comparisons, independent aggregate gates and source constraints before claiming preservation.
