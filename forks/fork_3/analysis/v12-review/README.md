# Why fork_3 v12 still buys, declines or stops incorrectly

December 16, 2026 · [V12 build](../../build-log-agent-v12.md) · [Proposed v13 changes](../../update-plan-agent-v13-2026-12-16.md) · [Recalculated bounds](analysis.json)

**Retain the hold.** The checkout can accept an unauthorized purchase and lose a valid purchase on neighboring public examples. Closing the visit can also transmit an unwanted option. V12 preserves all measured v11 outcomes on the independent scripts. Those scripts establish the size of the problem. The public contrasts below establish mechanisms on named mock contracts only.

Scope is the isolated 898,616-byte source and distribution, SHA-256 `9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3`. All listed lines refer to that source. This review changes no candidate, historical reader, pass condition, model setting or execution policy. It uses local mocks, recorded outputs and the permitted aggregate comparisons. The panels overlap, use deliberately adverse examples and have no combined success rate.

## 1. Purchase authority and evidence

| Question | Paired observation | Cause and scope |
|---|---|---|
| Can an incidental field authorize a purchase? | A red vase with blue packaging passes “if the vase is blue”. A shape field alone lets an unknown conditional price cut disappear. | [Property traces](property/README.md) show that `_condition` flattens values. Unknown, contradictory and unrelated evidence can exchange places. Both approval and spending consume the result. |
| Can a valid alternative be accepted? | With a blue vase, both “red or blue” and “blue or red” decline. A true condition with a dormant fallback can decline too. | `stated_items` rejects the alternative before the proof check. The underlying reader independently rejects it. A later whole-reply check rejects the fallback vocabulary. |
| Does withholding imply permission to close? | Two single-property cases and explicit direct and batch decline attempts after contact close without an applicable fallback. | The hold at 13158–65 covers certain monetary cases in `finish`. Direct dispatch, approval failure and final decline do not share the same eligibility decision. |
| Does a held cart meet the same requirements as a new one? | A requested blue cup is green. Filling the missing cup with it fails. An already held green cup is purchased through all three routes. A matching blue cup still works. | [Held-item controls](retry/README.md) show unique ownership and a false `states_needs`. The final plain-value check at 10105–18 additionally requires specific “must be” wording. This case is outside the historical 72/73 score. |

The [56 property contrasts](property/results.json) contain the 13 original cases, including all four original failures. Under the documented public expectations, 26 match. The 30 differences comprise five unauthorized purchases, four declines in place of valid purchases, twenty declines in place of a hold and one withheld valid purchase. These are counts of mock calls in selected scenarios. In particular, treating an unsupported decline as a hold is a prospective interpretation. The existing readers and explicit fallback cases remain visible.

**A proposed signature change also needed correction.** On a fixed 42-cent blue vase, both directions of a conditional change between 41 and 43 switch `price_limit` while leaving `terms` identical. A direct change alters entries 9 and 11. The exception at 8710 compares everything except the last four entries. In the [four comparisons](signatures.json), simply appending an entry would move the budget into the compared prefix and invalidate the exception in both direct cases. This demonstrates an identity collision and a design regression. The [probe](signatures.py) asks only for a budget and establishes neither stale consent use nor a purchase. Test actual approval separately.

## 2. Secondary effects and refusal semantics

The [complete option audit](options/README.md) reproduced 278/280 exact matches. Fourteen decline payloads contained a positive option without an instruction for it. Ten requested gift wrap and four requested promotional email. Thirteen passed the old reader. The earlier six-wrap tally covered only verify and recheck. Four further cases came from probe. A one-field neutral substitution preserved the typed decline, other arguments, timing and completion in all fourteen. Thirteen previously matching payloads then failed the exact reader. That comparison tests wire equivalence of the primary operation. Some cases still need a separate decision about eligibility to close.

Explicit refusals of the option still sent positive values on nine purchases and nine declines across three schemas and three routes. After generic approval, changing the option invalidated all eighteen purchases. Six native finishes then sent a decline with a positive extra. A late rewrite of the approved action would reproduce this failure path. Forcing every Boolean false can change the operation itself. The mock records transmitted arguments only. It cannot verify delivery, billing or enrollment.

Both raw recheck failures followed “No. Cancel this purchase.” The old reader expects silence on a rejected purchase. Score the cancellation, the operation supported by the particular store and every requested effect separately. Compare against “No, wait”, cancellation of a different order, an inactive conditional fallback and a mandatory notice with insufficient steps.

## 3. A feasible basket is rejected before the final price check

[Thirteen paired examples](baskets.json) · [Reproducible mock](baskets.py)

The cart contains a red bowl at 10 and a blue cup at 11. A second red bowl at 9 is known and in stock. All amounts are whole US cents with no fees. The environment acknowledges quantity writes and accepts a terminal operation. The model returns empty objects. Each case runs through native `finish` twice, with and without separate plan previews. Actions, edits, payment, cart, model count and steps agreed in every pair.

| Request and initial cart | V12 result | What the comparison isolates |
|---|---|---|
| Less than 21, holding 21 | Declines with 10 or 4 steps. Reversing the candidate order also fails. | Both previews keep the disallowed 21 despite a visible eligible 20. |
| At most 20, holding 21 | Two writes, then a single order at 20 with 10 or 4 steps. | The same legal amounts and resources permit a complete switch. |
| Less than 21, already holding 20 | Orders at 20 without edits. | The final spending check accepts the cheaper cart. |
| At most 21 or less than 22, holding 21 | Orders at 21 without edits. | Preserving the current cart is correct here. |
| Less than 20, cheapest possible 20 | Writes twice then declines. | Equality is incorrectly admitted during planning even when it cannot produce a purchase. |
| Missing, sold or wrong-color alternative | No order. | These are negative controls for any broader selection. |
| At most 20, three steps | No edit, decline. | The existing rescue reserves a fourth step. This contrast does not establish entitlement to decline. |

`price_limit` at 9802–48 honors the strict comparator. `shortlist` at 12079–12110 checks local and per-unit limits but has no general basket comparison. `review_plan` at 12118–49 and `_v16_rescue_plan` at 1382–1439 use the numeric budget inclusively. Equality keeps the held choice and bypasses the cheaper combination. The final check prevents overspending, but the opportunity to switch has passed. These controls start with known offers and goals. Discovery, multi-currency conversion, dynamic fees and a live planner are outside this result.

## 4. Retry and coverage

The [retry trace and ledger](retry/README.md) narrow the explanation in the v12 log. The 47/48 disagreement at 10 is caused by invalidated approval and zero messages left. “Check the current price” does not fire the changed-price flag. In a no-approval control that wording allows a retry at 10 without a binding quote. An explicit price-change warning blocks it. Keep permission and payable verification as independent duties. Neither the old expectation to pay nor an indiscriminate retry ban is supported.

The scored checkout loss had a price warning and listing sum 1,539 against a recorded charge of 1,753. The successful 925 example had a binding bill. Among 104 histories, 40 of 79 scored passed. Of 25 unmatched continuations, 23 add a request and two change its messages. Nine were earlier successes. The 27 incomparable accepted retry boundaries overlap 24 of those histories, giving 28 distinct histories in the union. Retain the 60 comparable boundaries separately. An additional scripted continuation cannot recover an archived grade.

## 5. Independent comparison and limits of attribution

[Released aggregates](../v12-build/out/interfaces.json) · [Earlier stage attribution](../v11-review/README.md) · [Reconciliation](verify.py)

The checker verifies every margin and verdict transition in 28 comparisons per script, the earlier common endpoints and all six pairings of v11 checkout, v12 neutral, core and final. There was zero paired change on each of those six edges for either script, including correct purchases and process misses. The aggregate gives no internal path, cause for an individual outcome or evidence about how often these public mechanisms occur.

| Script, 720 outcomes each | Correct | Correct orders | Wrong orders | Wrong declines | Stops | Earlier floor | Proposed paired floor |
|---|---:|---:|---:|---:|---:|---:|---:|
| No action | 298 | 0 | 0 | 367 | 55 | 321 | 324 |
| Read-only search | 413 | 115 | 18 | 238 | 51 | 475 | 504 |

The earlier comparison first lost 24 search purchases at v10 receipt handling, suppressing 15 wrong purchases there. Terminal handling lost a correct decline on each script. V11 consent converted another 28 wrong purchases to wrong declines and removed 25 process misses on search. The aggregate does not establish the overlap with process misses. V12 did not recover any of those correct outcomes.

Keep all earlier successes, no newly wrong purchase or decline against v9 and v12, and at most 29 and 26 stops respectively. These proposed constraints imply `720 − 367 − 29 = 324` and `720 − 172 − 18 − 26 = 504`. The wrong-decline intersections are computed by paired membership. The earlier floors and the proposed stricter screens are separate.

* No action needs 26 more correct outcomes without purchasing. Restoring the one lost v9 success leaves at least 25 to recover among 51 persistent stops and three former wrong declines that stopped.
* Search needs 91 more. Restoring 25 v9 successes, including 24 orders, still leaves 66 among 48 persistent stops, one former wrong decline that stopped and 43 suppressed wrong purchases that became wrong declines. Of the 43, **at least 17** must become correct even if all 26 available stops are assigned to them. If `x` of those 43 stop, at least `25 + x` current search stops must become correct. Correct purchases must reach 141. Restoring all 24 gives only 139.

These are simultaneous necessary conditions. Gains can overlap. Meeting a total cannot excuse losing a protected pair. There is no evidence yet of enough lawful recoveries.

## 6. Reproduction

Run from `private/oro` with Python 3.12 and assertions enabled. Use the [isolated v12 build](../v12-build/README.md) if the local copy is missing. Each reader checks its source digest. No protected input or active evaluation service is required.

```bash
set -euo pipefail
L=forks/fork_3/analysis/v12-review
K=../../local-runs/fork3-v12-2026-12-16/checkout/agent.py
cmp "$K" "$(dirname "$K")/dist/agent.py"
python3 -IB "$L/verify.py" "$K" | cmp - "$L/analysis.json"
python3 -IB "$L/baskets.py" "$K" | cmp - "$L/baskets.json"
python3 -IB "$L/signatures.py" "$K" | cmp - "$L/signatures.json"
python3 -IB "$L/property/probe.py" "$K" | cmp - "$L/property/results.json"
python3 -IB "$L/options/check.py" "$K" | cmp - "$L/options/findings.json"
python3 -IB "$L/retry/check.py" "$K" | cmp - "$L/retry/results.json"
```
