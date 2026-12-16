# Independent review of payable amounts and shopper limits

The v9 development build reproduced all 58 stored payable controls exactly. Across 29 deliberately selected scenarios, it sent an order in 12 of 19 expected holds and withheld three of 10 valid orders. Both order paths agreed in every scenario. The counts apply only to these deliberately selected test contracts.

## Confirmed findings

All line numbers below refer to v9. The acceptance criteria are in [section 2 of the plan](../../../update-plan-agent-v9-2026-12-16.md). Each case name is a key in [results.json](results.json).

1. **The first order skips fee and item checks.** In `initial fee over`, a complete cart reports 25 in merchandise, 4 in shipping and 29 total against a cap of 27 US cents. Both paths send the order. The identical view after a price refusal blocks it (`fee over`). The earliest loss is the return before reading any bill at 9256–9261. The item and fee check also exits without an incident at 9352–9354. The remaining scalar check at 9459–9466 compares line prices only. It correctly blocks a cap of 24. A 15-cent cup with a separate 14-cent limit shows the same split in `initial item over` and `item over with also`. Both first-order gaps also occur in v8.

2. **An explicit zero in a shopper answer disappears.** In `initial answer 0`, the shopper changes a 30-cent total limit to zero while answering a size question. Even with correct scripted extraction, the shared budget remains 30 and both paths send the 25-cent order. The interviewer shares state at 8127–8138, processes the answer at 14774–14780 and accepts only positive limits at 15234–15235. The initial brief and change-note checks at 5857 and 8645 already allow zero. A revision to 1 blocks and a revision to 25 passes. This defect also occurs in v8.

3. **Per-item attribution depends on internal item order.** At 9363–9369 only one amount per segment is read. Adjacent sentences and conjunctions leave two limits in one segment. The category matcher at 8323–8346 scores the whole segment and retains the first item on a tie. With the cup limit of 14 first in the text, bowl first in memory assigns 14 to the bowl and permits a 15-cent cup. Reversing only the internal item order blocks it (`cup first in prose` and `cup first also in plan`). A 27-cent basket cap leaves the violation intact. A strict “under 15” is missed even with the accepted separator. V9 improves on v8 for the clearly separated “Also” control.

4. **Declared charge roles are lost.** The scan at 9316–9335 considers only the top object and direct line keys. It ignores `charges` containing a shipping fee and final total, `surcharge`, and `amount_due`, even when the last conflicts with `total`. Both builds send orders in these three cases. Conversely, v9 treats subtotal as a final total and rejects an explicit line total before checking it. Adding either consistent field to `fee exact` prevents an otherwise valid 29-cent order. V9 correctly blocks an inconsistent bare total and handles an ordinary fee at the limit.

5. **Arrival order can override a declared quote revision.** In `older fee arrives last`, revision 7 costs 29 and a delayed revision 6 costs 27 against a cap of 27. V9 sends the order. V8 blocks both this case and a legitimate fee decrease because it compares merchandise alone with the total at v8 lines 9256–9262. V9 checks local step at 9283–9292, clears the previous bill at 9303 and compares only line prices and counts at 9344. It accepts a stale fee at 9348 but rejects a newer, explicitly superseding price in `new item price supersedes`. This regression depends on a store declaring ordered revisions.

## Scope and reproduction

[replay.py](replay.py) uses the existing offline basket and proxy fixture with a prepared cart, fixed roles and a synthetic store contract. It runs actual cart reads through `run_calls`, then proposes an order on the last step via `act` or `run_calls` (5690–5702 and 12253–12272). Recovery cases first receive a scripted price refusal. Only the shopper-answer cases use a scripted model reply. The script checks outbound calls and completion. It does not measure planning, the frequency of these store contracts, live charges or grading. The common repair is to keep confirmed cart costs independent of refusal history, reconcile scoped amounts by the declared revision, and retain each limit with its own item and comparison operator through every update.

From this directory, pass the v9 checkout file to the following command. The reader pins both builds, both fixtures, the original control reader and its saved output. Two runs produced byte-identical results.

```sh
python3 -I -B replay.py /work/_tensor/oro/local-runs/anthony-2026-12-16/f3v9/checkout/agent.py | cmp results.json -
```

| Input | SHA-256 |
| --- | --- |
| v9 checkout | `163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10` |
| v8 recovery | `edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938` |
| Results | `46b7ee338264f3fcff0eabc0cf839b6ff7f630415354abb5b75cc6e65dc5ec95` |
