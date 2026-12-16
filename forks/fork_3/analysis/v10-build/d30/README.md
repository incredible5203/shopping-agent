# Independent D30 review of fork_3 v10

December 16, 2026

See the [independent follow-up](followup.md) for two later builds. This initial assessment concerns the original pinned pair.

**Hold selection.** The aggregate comparison fails the v9 retention gate. Independent public probes confirm two routes from a valid purchase to an incorrect decline, a lost decline and a newly unsafe order. The specific causes of the protected losses remain unresolved under D34.

## Evidence boundary

I used the two pinned sources, the public offline proxy convention and the permitted [aggregate comparison](../interfaces/interfaces-initial.json). The original comparison file read here had SHA-256 `f222c339d0720dc1caa21da0f5c915f89fc9c93ebe6f9c61b301a9bc9f77e4a6`. The linked archive has SHA-256 `203cd4ad394887572dbf253efe342928da8dbbd57c4bb1203234c98ee71a2f74`. Its source hashes, paired loss counts, transitions and per-feature change counts match those reported here. The bytes differ. I did not read or execute protected cases, policies, mechanisms or the driver. I used no practice data, paid calls or implementation edits. Each public probe uses a new synthetic store. There is no case-level join with the aggregate comparison.

| Source | SHA-256 |
| --- | --- |
| v9 checkout | `163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10` |
| v10 integrated | `17081e984d4a28d6b9295f2b0588572caaf3edd0e43042df1b181deeaf8f69ae` |

### Paired results on the approved comparison

- Search lost 25 correct verdicts and gained none. Of 438 correct, 413 remained correct. Correct orders fell from 139 to 115, with 24 losses and zero gains. The 25 losses divide into 23 incorrect declines and two stops. Another 15 wrong orders became wrong declines and one wrong decline became a stop. The decline count therefore rose by 37. The reduction in wrong purchases cannot establish safety.
- The 23 correct-to-wrong-decline changes split across K0 flat twins (17), C1 items array (2), C3 operation enum (1), C4 set quantity (2) and S1 nested query (1). Both correct-to-stop changes were in F3 decline reason. This breakdown follows from the per-feature changes, feature totals and the allowed overall transitions. A common purchase path merits inspection even when argument shapes vary.
- Without actions, correct verdicts fell from 299 to 298, with one F3 correct-to-stop. The other three changes were wrong declines becoming stops in E1, E4 and F3. No orders occurred. Feature counts cannot establish whether the two arms lost the same case.

## Independent public probes

[Reproduction](probes.py) and [wire records](results.json) cover 19 contracts on both versions. The harness injects the same interpreted request, roles, keys and budget into each Cairn instance. Where an item exists, it uses `run_calls` for search and cart mutation and checks the recorded SKU and quantity. It then invokes `finish` through the real dispatch path. The empty-store controls start at fallback with no cart. The proxy responds locally to every call. A terminal reply ends the mock. The independent validity check compares the wire operation with the expected operation and checks any required merchant reference. A terminal reply alone cannot establish semantic correctness. These probes test controller behavior given the specified state, without measuring model planning, real charges or live frequency.

### 1. Confirmed spending violation and incorrect declines from unit counts

The store documents final unit prices in US dollars, no additional charges, and total quantity as a count. It offers one available lamp at USD 12. The cart holds one. `over_cap_count_only` gives the shopper a USD 5 basket cap. The cart response is `{"lines":[{"sku":"L318","qty":1}],"total_quantity":1}`. V9 declines. V10 constructs an empty price table with `due=1.0`, reports no fault and sends `place_order`. Removing the count or replacing it with `total=12` restores the decline on both versions. This is a new over-budget dispatch on the public contract.

The reverse error occurs with no cap and an explicit USD 12 line price. Adding the same count produces an incomplete invoice and a charge verification fault. V10 declines while v9 purchases. This holds for flat and array cart arguments and with an additional correct monetary total. See `count_total`, `array_count_total` and `money_and_count`. The controls `plain`, `money_total` and `array_money_total` all purchase on both versions.

V10 normalizes the key to “total quantity”. At lines 9347, 9431 and 9453, a word match on “total” puts the count in the set of payable amounts. Lines 9465–9478 accept a lone number without priced lines or reject a conflict with the actual price. The former flows through `total_only` and `price_limit` (9328–9331, 9497–9512), the latter through `checkout_risks` (9582–9583). V9 retained a separate basket check at 9466. A correction should identify monetary scope before reconciliation, retain actual charges and test both directions of error.

### 2. Confirmed missed dedicated purchase

The tool `complete_purchase` takes no arguments and explicitly completes a purchase at the displayed prices. In `purchase_verb`, both carts are valid and report no faults. V9 orders. V10 returns no operation and declines. Changing only the description's opening from “Complete purchase of” to “Purchase” restores the order (`purchase_doc`). V10 lines 5296–5302 and 11955–11958 explain the difference. Preserve independent operation checks for ambiguous or shared tools.

### 3. Confirmed missing decline and merchant reference controls

The dedicated `decline` requires a nonempty string `reason`. With no field description or prefilled reason, v9 sends a valid explanation and v10 stops (`reason_empty`). Supplying the explanation or documenting a customer-facing reason restores the v10 decline. V10 `quiet` (11983–11992) only generates wording for selected documented fields. The fallback at 12691–12694 rejects missing arguments.

When the brief supplies both `reason` and `merchant_reference`, v10 preserves both while v9 corrupts the reference. When only the reference is supplied, even an explicitly customer-facing reason cannot rescue v10. `ending_args` (11850–11857) discards the incomplete payload before `quiet` can add the explanation. The resulting proposal lacks the existing reference. See `reason_merchant_complete`, `reason_merchant_partial` and `reason_merchant_visible`. Preserve supplied merchant data, fill a missing reason only where authorized, and validate the full payload and its direction again. Reverting to v9's broad rewrite would reintroduce the reference failure.

These findings justify forward tests. The aggregate evidence cannot apportion the protected losses to these causes. A fresh independent comparison is needed after any change.

## Replay

From the private repository root with the pinned sources available locally, run the following command. The script checks the hashes before loading the modules.

```sh
runs=/work/_tensor/oro/local-runs/anthony-2026-12-16
review=forks/fork_3/analysis/v10-build/d30
python3 -I -B "$review/probes.py" "$runs/f3v9/checkout/agent.py" "$runs/f3v10/integrated/agent.py" | cmp - "$review/results.json"
```
