# Fork 2 v22 · Cross-function impact and acceptance tests

16 December 2026 · [Final plan](../../forks/fork_2/update-plan-agent-v22-cart-evidence-2026-12-16.md) · [Initial Codex review](review-Codex.md) · [Build record](../../forks/fork_2/build-log-agent-v22-cart-evidence.md)

**Keep the current development build on hold.** The 37 additional local cases below exercise the same checkout amount in budget enforcement, customer messages and product comparison. They reproduce both unsafe approvals and lost valid purchases. The tests use the pinned development source `97b8f55bf` and scripted local stores. They establish the mechanisms and leave the frequency of each failure in live use unknown.

## 1. What changed the plan

| Paired experiment | Observed on the held build | Required behavior for the repair |
|---|---|---|
| [Six limit cases](out/amounts-Codex.txt#L1) | After a refused 170 the cart read reports 220. An item cap of 130 supplied **before** a total-only read blocks checkout. The same cap **after** that read lets the order through using the old catalog price of 100. The cardigan costs 150. | Both timings must block the retry until the line is proved affordable. A read with the real 150 must block it outright. Preserve the 220 purchase with no item limit. |
| [Ten receipt cases](out/amounts-Codex.txt#L7) | A delivery charge of 40 is accepted at a 260 cap. Adding the declared aggregate `fees=40` that includes that delivery loses the order. The build also declines when 150 cents is repeated as USD 1.50. | Buy at 260 in both fee presentations and decline at 259. Accept the equivalent unit price at 220, reject 219, preserve rejection of USD 1.00 or EUR 1.50 as conflicting proof. Keep unselected gift wrap out. |
| [Eleven message cases](out/units-Codex.txt) | USD 1.50 before a notice or approval produces the text `1.50 US cents` and an order at 150 cents. Showing USD 1.50 **after** a correct notice or yes causes a decline on the last step. | Say 150 US cents or USD 1.50. Preserve a correct notice and valid approval on a pure unit change. With only one action left, decline after a real change to 160 requiring a renewed duty, or after a no. |
| [Four comparison cases](out/prices-Codex.txt#L1) | A 120 rival is shown only when the catalog says 150. The objective check confirms an advantage only when the current cart says 150. Two of four presentations disagree with the comparison. | Use the actual quoted price to decide whether 120 is cheaper. Test both 100 and 150 with matching and stale details. These cases measure the review input and decision only. |
| [Six veto cases](out/prices-Codex.txt#L5) | On a blue item with a 120 cap, the price check refutes the old 150 conflict at 100, yet the earlier veto still prevents dispatch. The unchanged 100 case orders. | Permit blue at 150 → 100. Block 100 → 150 and 150 → 150. Keep the independent brown-versus-blue rejection at 100 even when the price conflict clears. |

These observations supplement the [22 paired checkout executions](out/checkout.txt) on both sources and [five earlier review cases](out/review.txt) on the held source. Some cases intentionally repeat a condition across builds. Never add these counts to the historical assertion totals.

## 2. Interactions the implementation must protect

For each row, record the inputs available at the decision, the changed fact, the expected action, the observed store calls and the final outcome. Compare the same state on both sources and the repaired candidate. The matrix includes **prospective tests** beyond the observations above.

| Change and affected code on `97b8f55bf` | Failure to prevent | Positive and negative controls |
|---|---|---|
| [Cart writes](../../forks/fork_2/agent.py#L11485), [receipt validation](../../forks/fork_2/agent.py#L13961) and [reads](../../forks/fork_2/agent.py#L14014) | A late receipt, nested error or equal-quantity rewrite certifies the wrong revision. A mandatory read strands A/B. | Full A/B write with exact quantities succeeds without another read. Require a read after an acknowledgement when proof is missing. Test a removed and reinserted SKU with reset price, reordered rows, duplicated or missing line, stale read, partial application, failed no-op and failed refresh. Never count the refused attempt as an order. |
| [Payment](../../forks/fork_2/agent.py#L2754), [limits](../../forks/fork_2/agent.py#L2822) and [line checks](../../forks/fork_2/agent.py#L11995) | A global line-price requirement blocks valid orders. A total alone conceals an item breach. Fee deduplication by amount loses distinct charges. | Vary the capped line, each-unit cap, strict and inclusive boundary, zero, quantity two, mixed units, aggregate and independent equal fees. Compare 150 versus 180 with only the unrelated line unpriced. For the split-SKU example check the independent sum separately from purchase eligibility. |
| [Total text](../../forks/fork_2/agent.py#L10931), [approval](../../forks/fork_2/agent.py#L10968) and [reply conditions](../../forks/fork_2/agent.py#L11142) | A number loses its unit, an approval transfers to another basket at the same price, or a duplicate prompt exhausts the message allowance. | Test identical terms, same-price substitution, altered quantity, earlier no, missing explicit yes, real repricing, conditional threshold, failed delivery, no permission to ask and simultaneous notice and approval. Check exact amount, unit, count and order of messages. An offer read alone must not solicit another approval. |
| [Finish reserve](../../forks/fork_2/agent.py#L2146), [end planning](../../forks/fork_2/agent.py#L13684), [cart construction](../../forks/fork_2/agent.py#L14207) and [refresh attempts](../../forks/fork_2/agent.py#L14070) | An extra read consumes the last step, or a previous total-only read prevents a newly necessary item check. | Give exactly enough steps for refresh, each required message and checkout, then remove one step. With two separate messages and a final action, three steps leave no optional read. For exhausted allowances, tool failures and repeated identical notes, require bounded calls and an explicit safe ending. |
| [Stock evidence](../../forks/fork_2/agent.py#L13950) and [last guard](../../forks/fork_2/agent.py#L13438) | A fresh price releases a definite stock refusal. An overly broad hold eliminates a proven replacement. | Combine price and stock changes. Deny a definite shortage even with a valid total. Preserve explicit restock in sufficient quantity, a proven substitute, and valid evidence resolving a tentative hold. Require quantity two proof when two are requested. Leave the five unnamed events unresolved unless the policy had identifying evidence. |
| [Discovery](../../forks/fork_2/agent.py#L12542) and [objective test](../../forks/fork_2/agent.py#L12476) | Filtering removes a valid option, or an ambiguous title forces an unsupported swap. | Retain sale badges, plural variants, sizes and the longer 24 versus 20 inch item. Test a genuine bundle against alternative kinds, unknown material, buttons for a garment and bookends for a dining set. Preserve bounded ordering, `cheaper_read` and the three-entry fallback. Check visibility, proof, veto, swap and actual order independently. |
| [Cached verdict](../../forks/fork_2/agent.py#L12104), [checked key](../../forks/fork_2/agent.py#L12296) and [message status](../../forks/fork_2/agent.py#L10902) | An earlier yes, no or unresolved comparison outlives its reasons. Global invalidation needlessly repeats approval or review. | Run improved and worsened prices, unknown → available → sold out, remove and restore the same cart, unrelated SKU updates and identical reads. Keep independent reasons. On unchanged evidence require identical prompts, no extra model, shopper or store calls, and no loss of finish reserve. |
| [Dispatch](../../forks/fork_2/agent.py#L2344) and [terminal selection](../../forks/fork_2/agent.py#L13438) | An emergency route bypasses a refusal, or a shared terminal tool buys on decline. | Run all six routes in the plan with ordinary and shared buy/decline arguments. Trace the exact arguments, step, attempted and completed orders, SKU quantities and charge. Stop queued purchases after a refusal or exception. A valid final-step purchase must still work. |

## 3. Historical exposure and limits of the evidence

[Recorded order counts](out/exposure-Codex.json) use the [registered jobs](../../forks/fork_2/analysis/v22-plan/checkout-correction-matrix.json). For ordered episodes the audit reconstructs store calls, canonical observations and endings under the recorded variants and shopper seeds. It counts separate cart reads between the last confirmed write and purchase. The [A/B tool contracts](../../tests/r20_replica_world.py#L108) supply the whole cart and total on a write and omit the dedicated read.

| Paired scope | Orders | Complete purchases | Complete without a separate read after the last write | Complete without a read tool | Complete at the step limit |
|---|---:|---:|---:|---:|---:|
| Original 130 | 96 | 39 | 2 | 1 | 0 |
| Frozen G 78 | 62 | 18 | 4 | 4 | 0 |
| Immediate 46 | 25 | 18 | 2 | 1 | 1 |

The columns can overlap. These counts measure exposure to a blanket read requirement. They cannot predict how many orders a modified agent would lose. The one unfinished G episode remains outside both orders and declines. The immediate archive contains 17 correct singles, one complete basket and two correct declines.

[Strict replay results](out/records.txt) establish preservation of 14/18 immediate successes and 0/39 older successes on the held build. The remaining 4 and 39 have unresolved endings. Of the 15 immediate and 107 older request interruptions, 15 and 106 respectively first show a missing candidate action. Keep them separate from a real changed store call. Review the [two lost review listings, third changed single and native-mismatched basket](../../forks/fork_2/analysis/v22-plan/cart-evidence-preservation-review.md#L159) individually.

Preserve the actual timeline. In the [sweatshirt case](../../forks/fork_2/analysis/v22-plan/cart-evidence-preservation-review.md#L117) the 3,199 alternative qualifies at step 20 and receives a stock refusal at 35. In the [dining set case](../../forks/fork_2/analysis/v22-plan/checkout-correction-paid-failure-analysis.md#L139) releasing the unsupported block permits 3,212, which still grades `not_the_best_option`. Report all 11 repeated blocks in that episode and 35 + 25 false freshness holds in two KE6 episodes as attempts within episodes.

## 4. Reproduction

From `private/oro` run the [amount](scripts/amounts-Codex.py), [message](scripts/units-Codex.py) and [price comparison](scripts/prices-Codex.py) controls. Their assertions deliberately reproduce the observed historical behavior, including the defects. For acceptance use a separate candidate suite with the desired outcomes in sections 1 and 2. The [archive audit](scripts/exposure-Codex.py) needs read access to the original local run directories, including the five immediate jobs for `--immediate`. Compare its output to the saved fingerprints before relying on the counts.

```bash
set -euo pipefail
N=notes/review-fork2-v22-cart-plan-codex-2026-12-16
for name in amounts units prices
do
    python3 -I -B "$N/scripts/$name-Codex.py" | diff -u "$N/out/$name-Codex.txt" -
done
python3 -I -B "$N/scripts/exposure-Codex.py" --immediate | diff -u "$N/out/exposure-Codex.json" -
```
