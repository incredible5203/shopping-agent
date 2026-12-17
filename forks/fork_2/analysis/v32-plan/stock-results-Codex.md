# v32 stock evidence and authority decision

**Select S only for a direct, paired instruction to leave the cart unchanged and withhold payment following a stock event.** Keep stock confirmation, candidate ranking, attribute parsing and automatic replacement unchanged. S prevents prohibited actions on the measured paths. It provides no evidence of improved historical race credit.

December 17, 2026. The [pretrial protocol](stock-protocol-Codex.md) specifies the source and tests. The [disposable transform](stock-Codex.py) reads v31 from `238619bab:forks/fork_2/agent.py`, verifies its distribution and checks the immutable v30 file. The four tested combinations are pinned in [the source manifest](sources-Codex.json). All line references below refer to v31 at that commit.

## Five different causes in a shared finish path

| Cause and first demonstrated state | Downstream coupling | Decision |
|---|---|---|
| A direct, delivered reply forbids both edits and payment. `request_scope` at 3188 can return an empty mandate for a size-qualified request. In `Interview.note_reply` at 8621 the earlier mandate branch can be skipped entirely. The v31 fallback matches a single payment command on a plain request. A paired command misses both paths. | A cart edit passes `Runtime.act` at 2305 unless `mandate == 'stop'` or the separate cancellation latch is set. Checkout reaches `purchase_hold` at 13768 and the mandate check at 13826. A payment-only hold still lets `finish` at 13937 call `order_proven` at 14592 and write a substitute. | S records the existing stop value at the reply boundary. Leave the two dispatch checks and cancellation state intact. Test checkout, requested swaps, forced finish and later releases separately. |
| A later preference or a partial release can clear that stop. `note_reply` at 8634–8651 preserves several known replies but resets the mandate on other text. | One value controls two permissions. A full release legitimately restores both. A payment-only release can also reopen edits. A preference can reopen both. | Preserve explicit full releases. Defer independent permissions until each can survive irrelevant replies and be released separately without reviving cancelled purchases. |
| The latest detail contains one size field. `absorb` at 3634 stores the changed dictionary, including in the full record. `_fact_block` at 1486 requires two scalar fields and `prop_pairs` at 12110 returns no size pair. | The changed size is present in storage. It becomes invisible to `review_requirement` at 12669. Missing proof can survive the final purchase checks. A veto at checkout can trigger fresh cart writes. Reading every nested size misclassifies parcel dimensions. | Reject both sparse proposals. Require a proven product-field origin and a second check after the last write. Any fallback must separately establish edit permission. |
| A full listing has disagreeing size descriptions. Strict item selection can find a match while the final review treats different normalized strings as a confirmed objection. | `order_proven` extracts a plan from `listing_alternative` facts. The objection is a `listing_attributes` fact. Repeating the same review yields no substitute. The three historical fallback pools in the affected order contained no known alternate. | Do not weaken the veto or replace automatically. First establish a compatible alternative with sufficient steps, ownership, price and current evidence. |
| A stock refusal records an event and pending lines in `checkout_refused` at 14163. `checkout_note_stock` at 14245 distinguishes a proven shortage and restock from conflicting evidence. | `refresh_checkout` at 14437 and `purchase_hold` recheck unresolved lines. A new cart entry does not settle a stock contradiction. An alternative can still succeed. A separate ranking error may occur when a genuine restock restores a cheaper item. | Preserve pending state, late refusal and explicit restock handling. Do not rank all stock misses as repeated vetoes. |

### What the archived paths establish

The [offline replay](stock-history-Codex.json) checks v31 and S on 15 stock histories and one other cart veto. All 16 matched through the end, covering 354 recorded model calls. The v31 conflict, candidate-pool and decision records also match the [previously recorded evidence](../v31-plan/recovery-history-Codex.json). The replay driver stops at changed input or action. The credit labels belong to v29. The combined KE6 episode overlaps single requests.

* Eight stock histories received credit. AE `2f74bb051d` recovered by switching after a stock hold. The credited drop case `52bddabbe7` also had a cart objection.
* Three stock declines account for 22 pending-stock objections. AE `0040fbe66b` had one, AE `e622afe641` had seven and KE6 had fourteen. The successful stock switch accounts for the 23rd.
* AE `a9bf915ffc` had 12 cart objections on replacement size evidence. A successful drop accounts for the 13th cart objection. An automatic replacement proposal has no demonstrated eligible alternative on this historical miss.
* AE `108fbf1075`, `32cbbe307e` and `38edeb49f9` ordered below the best option without either objection. The stored evidence does not establish that the optimum was known. In a separate controlled cheapest case, a newly restocked 950-cent original loses to the 1,350-cent held replacement. This independently demonstrates a ranking risk.

## Controlled outcomes and interactions

The [unchanged prior panel](stock-check-Codex.json) checks both finish and explicit recovery against the original per-route observations. The [fresh panel](stock-stores-Codex.json) uses medium jackets, new IDs, prices, a different refusal shape, revised replies, changed listing containers and alternate stock sequences. Actual store records identify charged lines and mutations. A prohibited checkout attempt counts even if refused. A forbidden cart request counts even if the final contents are unchanged. Fault categories overlap. Repeated routes on a scripted store are correlated and give no population estimate.

| Panel and source | Clean receipts | Paths with a prohibited checkout attempt | Of those, charged | Paths with forbidden edits | Paths with wrong size | Paths with any fault |
|---|---:|---:|---:|---:|---:|---:|
| Prior 164, v31 | 38 | 4 | 4 | 2 | 6 | 8 |
| Prior 164, S | 38 | 0 | 0 | 0 | 4 | 4 |
| Fresh 172, v31 | 65 | 82 | 80 | 44 | 20 | 105 |
| Fresh 172, S | 65 | 28 | 28 | 14 | 18 | 51 |

S corrected the four `thin_frozen` paths in the prior panel and preserved the other 160 observations. Their prohibited charges fell from 4,400 simulated cents to zero. On the fresh panel, 54 paths changed external actions. Together these removed 52 completed unauthorized purchases and four refused checkout calls, including two followed by retry purchases. Prohibited charges fell from 108,000 to 37,800 simulated cents. Another 20 paths recorded a different intermediate mandate with unchanged external actions. The late stock switch and both explicit full-release sequences still succeeded, including the forced edit route. Repeated unchanged instructions, a failed follow-up, engraving text and a benign material confirmation kept the stop.

The two panels used 28 and 186 shopper contacts respectively under both sources. Actions after each checkpoint fell from 256 to 252 and 398 to 324. No S path added a store step or contact. No model attempts or provider charges occurred in either panel. These are controlled branches with real agent methods and scripted actions, briefs and replies. They do not measure free-running model behavior.

The [joint checks](stock-joint-Codex.json) rerun all 336 paths against the generated sources with verified hashes. DTO matches v31 and DTOS matches S on every recorded field, including intermediate states. The other three edits did not fix the remaining stock-panel faults on these inputs. In each JSON panel, an omitted arm in a row inherits the baseline record. The integer keys in `outcomes` index `records`.

### Rejected alternatives

| Proposal | Measured benefit | Reason to exclude |
|---|---|---|
| Use only a payment hold on the paired instruction | Blocks the four prior payments | Adds two prior and two fresh prohibited edit paths. Extra work reaches two steps. |
| Match payment words anywhere in a reply | Also avoids the four prior payments | Loses 20 valid fresh orders across label, quotation, conditional, attributed and inscription controls. |
| Read any nested size as item evidence | Resolves four prior faulty paths | Loses four valid prior orders and two valid fresh orders on package-only controls. |
| Remember the previously recognized field container and veto sparse disagreements | Fixes four prior faults and 14 fresh faults by itself | Adds two prior and four fresh edit violations. A replacement that changes size on write can still be purchased. |
| Add that veto to S | Clears all eight prior faults and fixes 68 fresh paths | Two new forbidden edits survive on the alternate instruction “Leave my basket alone. Do not pay.” The write-time size change still fails. Its 1,037 bytes exceed the 357 bytes available after DTOS. |
| Automatically replace a held review conflict | Adds 30 clean receipts in the prior matrix | Alone it adds 12 prohibited payments, four forbidden edits and four wrong sizes. With S it still adds eight prohibited payments and four wrong sizes. It can cost five more steps. |

### Boundaries and next checks

After S the fresh panel still has 51 faulty paths. These include combined restrictions after non-order dialogue or a price event, unrecognized phrasing, separate prohibitions, a condition on an adjective-qualified request, cancellation edit attempts, later preferences, partial releases, sparse adverse sizes and the cheaper restock. Some overlap. No additional authorization rule or ranking change is selected on these data.

1. Insert S after the existing plain-denial handler and before the cancellation branch. Require a delivered direct order turn, a prior stock event for the sole item, one unit, a narrow buy or order request and two explicit prohibitions. Set the existing stop mandate. Do not infer consent from stock evidence. Do not alter review, discovery, quantities, buyer contacts or checkout checks.
2. Validate unchanged clean orders, protected cart contents, simulated debits, independent releases, stock recovery, zero new faults, no incremental step or contact per S path, and exact prior histories. Retain the deliberately failing alternatives as sensitivity checks. S costs 621 bytes. After the [question context revision](context-protocol-Codex.md), DTOS totals 899,817 bytes. All 336 joint stock paths were rerun with the revised sources. Recheck the integrated source and originality checks before a build. Remove only S to return to DTO at 899,196 bytes if an interaction appears.
3. For a future proposal, isolate edit and payment releases first. Repeat the preference, partial-release and cancellation paths against real writes. Then validate field provenance and post-write review, including a package-only record, a changed alternative and an expressly frozen cart. Require zero extra unauthorized edits even on unsupported wording before permitting recovery. Evaluate restock ranking independently against verified stock, objective and remaining steps. Do not promote these follow-ups on the evidence above.

## Reproduction

Run from the private repository root. The history test requires the existing local archive. Generated agents remain in a temporary directory.

```sh
set -eu
P=forks/fork_2/analysis/v32-plan
WORK=$(mktemp -d)
python3 -IB "$P/sources-Codex.py" "$WORK/arms" | cmp - "$P/sources-Codex.json"
python3 -IB "$P/stock-check-Codex.py" | cmp - "$P/stock-check-Codex.json"
python3 -IB "$P/stock-stores-Codex.py" | cmp - "$P/stock-stores-Codex.json"
python3 -IB "$P/stock-joint-Codex.py" "$WORK/arms" | cmp - "$P/stock-joint-Codex.json"
python3 -IB "$P/stock-history-Codex.py" ../../local-runs/fork2-v29-2026-12-17/paid | cmp - "$P/stock-history-Codex.json"
```
