# Why fork_3 v11 still loses checkouts

December 16, 2026 · [V11 experiment](../../build-log-agent-v11.md) · [Proposed v12 work](../../update-plan-agent-v12-2026-12-16.md) · [Recomputed evidence](analysis.json)

**Keep v11 isolated.** An independent operator replayed the recorded build stages. The consent edit prevented 28 wrong purchases on the search script. All 28 became wrong declines. The bill edit recovered none of the 24 valid orders lost in v10 on that script. New public examples also show both unsafe attempts and lost valid purchases. These findings do not establish which individual protected input reached which source branch.

## 1. Locate the first change

[Operator aggregates](interfaces.json) · [Endpoint comparison](../v11-build/out/interfaces.json) · [Checker](verify.py) · [Earlier v10 attribution](../v10-review/README.md)

The operator used the same two offline scripts, adapters, driver, control sources and interface manifest as the final v11 measurement. Each script covers 360 pairs and 720 outcomes per engine. The checker reconciles the 78 cross-engine comparisons on each script for four references and nine v11 stages. It checks every retained, lost and gained count, each verdict transition against both margins, and every original endpoint pair. Within-engine twins are a different comparison. No protected inputs or mechanisms are used here.

| Script | Version | Correct | Correct orders within correct | Wrong orders | Wrong declines | Stops | Process misses |
|---|---|---:|---:|---:|---:|---:|---:|
| No action | v9 | 299 | 0 | 0 | 370 | 51 | 0 |
| No action | v10 and every v11 stage | 298 | 0 | 0 | 367 | 55 | 0 |
| Read-only search | v9 | 438 | 139 | 61 | 173 | 48 | 31 |
| Read-only search | v10, neutral, A, B and T alone | 413 | 115 | 46 | 210 | 51 | 25 |
| Read-only search | C, core, evidence, schedule and checkout | 413 | 115 | 18 | 238 | 51 | 0 |

- **V9 to v10.** Terminal dispatch first turned one correct decline into a stop on each script, along with three wrong declines on no action and one on search. The receipt edit on search turned 23 correct orders and 15 wrong orders into wrong declines. One more correct order stopped. The same receipt boundary removed six process misses.
- **V10 to v11.** Neutral cleanup, bill A, spending B and terminal T alone made zero paired changes on both scripts. From B to [C](../v11-build/consent.py) alone on this path, 28 wrong orders became wrong declines and 25 process misses vanished on search. Misses can overlap verdicts. The aggregate does not say which ones did. Adding T, testing recovery or scheduling separately on core, then testing the final combination with shared cleanup changed no further measured memberships. There was no invalid call, hang, error or responder fault. Zero paired changes cannot prove equal internal behavior or isolate separate effects inside a combined edit.
- **Cumulative.** Search lost 25 v9 correct outcomes and gained none. There are 66 newly wrong declines, comprising 23 lost correct orders and 43 suppressed wrong orders. One former wrong decline stopped, giving a net increase of 65. All 48 prior search stops and all 51 prior no-action stops persisted. This explains why fewer wrong purchases alone yielded no additional correct ending.

## 2. Establish code causes on visible contracts

[Paired checkpoints](stages.json) · [Stage reader](stages.py) · [Build hashes](../v11-build/out/build.txt)

These are fault-directed public diagnostics written after the original checks. They start with known shopping state and exercise the real checkout code with scripted transport. Route repetitions share fixtures. The panels have different scoring rules and cannot be summed into a performance estimate. The table counts paired changes from the immediately preceding stage, with T also checked alone. A previously wrong amount that becomes a missed purchase remains a failure.

| Panel | Before | After | Measured boundary | Gains | Losses |
|---|---:|---:|---|---:|---:|
| First order and amount | 16/38 | 20/38 | Neutral to A | 9 | 5 |
| Limits and product requirements | 30/40 | 29/40 | A to B | 5 | 6 |
| Consent and endings | 22/36 | 24/36 | B to C | 4 | 2 |
| Same panel with terminal checks | 24/36 | 24/36 | C to core | 4 | 4 |
| Same panel with T alone | 22/36 | 22/36 | Neutral to T, same four gains and losses | 4 | 4 |

### Amount and currency

[Trials](charges/check.py) · [Amounts, states and effects](charges/evidence.json) · [Bill edit](../v11-build/bill.py)

With two fixed USD 6 items and a USD 12 cap, quantity confirmation alone permits the correct order. Adding only matching currency, denomination, a true binding flag or a false stale flag blocks it. At v11 lines 9492–9515 these fields trigger full receipt parsing. Without repeated unit prices or a payable, validation leaves an incomplete invoice. Lines 9782–9783 then demand verified charges. The opposite evidence also matters. Currency mismatch and stale data at the recognized paths are now blocked. Removing the trigger would lose that protection. A collection-sites table still competes with the cart table when its description lacks the recognized display wording.

The inverse defect occurs when the early return skips validation of a line currency, currency code, partial flag or expired cache. The amount reader also misses explicitly documented taxes, shipping amount and amount to collect. At 9470–9479 the display filter discards tax from an inclusion clause before checking its prepaid condition. With precisely the same 1 USD tax, prepaid true correctly costs 12 and false costs 13. V10 withheld both. V11 sends both at a computed 12.

On both direct order and finish, v11 ordered at the right calculated amount in 9/19 legal cases, missed seven and ordered three while understating the amount. It attempted 8/19 prohibited purchases. The mock records attempts. No real amounts were charged. A controlled intervention changed only the input to `read_bill` using the mock’s declared contract, without the budget or expected verdict. All 19 legal orders and amounts and all 19 prohibitions then matched. This shows sufficiency for this fixed-price mock. It supplies no rule for an unfamiliar store, a changed price, a partial write or a cheapest-choice objective.

### Spending and line ownership

[Trials](limits/check.py) · [Inputs, allocation and wire actions](limits/results.json) · [Limit edit](../v11-build/limits.py)

- At 4168–4210 the first cap in a section can hide the next. With a 23-cent total limit and a 10-cent blue cup cap separated by a comma, an 11-cent cup passes. A period restores the check. Conversely, “combined” forces basket scope even when it qualifies two blue cups. Two 6-cent cups comply with their 12-cent cap. A separate 10-cent bowl is wrongly included.
- At 4212–4249, 8479 and 15237, direct amendments and a model-supplied scalar apply different tests. On a 21-cent basket with a 20-cent cap, valid and negated instructions to raise it to USD 0.21 both authorize the purchase. “I can go up to 21 US cents in total” fails. A direct conditional raise holds whether the color condition is true or false. A scalar can let the false condition through. Correct conversion and rejection of an unrelated weight are gains to retain.
- The budget check uses `order_check(True)` to assign two same-category lines. At 9811–9824 `buy_faults` instead finds two possible category owners and skips the requirement comparison. A blue bowl with 450 ml against a 500 ml minimum is purchased at its legal 11-cent cap in both enumeration orders. The allocation and contradiction are present. V10's ambiguous cap had hidden the defect by blocking the good 500 ml twin too. Without the local cap both versions already send the bad order.

Direct, batched and finish routes agreed on purchase presence. V11 missed 3/18 eligible purchases and attempted 8/22 prohibited ones. Two of the three newly unsafe attempts are the same capacity defect with reversed ordering. A withheld purchase does not establish entitlement to decline.

### Consent, notification and terminal validation

[Trials](endings/read.py) · [Messages and terminal arguments](endings/observations.json) · [Terminal edit](../v11-build/terminal.py)

- The cancellation pattern at 5286–5288 matches the inner “cancel my order” in a negation and misses “Please cancel my order now.” The first wrongly declines. The second purchases. Assent to the price followed by explicit rejection of the order can also lead to purchase.
- The question checks at 8493–8516 require only a partial item match for some phrasing. A bowl or an extra line can pass in a vase proposal. At 8607–8615 the reply path recognizes a restated total without comparing the reply's quantity. The new one-vase approval succeeds, but two vases at the same amount also authorize one. A matching quantity-first approval still fails.
- At 8576–8594 evidence for a non-approval duty can be any cited delivered line. A previous color question clears a required decline notice just as a real notice does. In the two-duty controls, two steps suffice for yes then purchase. With no, two steps force a protective stop and three permit a notice and decline.
- At 12071–12081 the branch counter treats `anyOf` as exclusive. A supplied reference matching two valid branches disappears from the wire because no decline is sent. A supplied reason can instead be replaced by generic text. At 12213–12224 the shortest template needs 16 characters, and “reason” can elicit prose for a merchant code that expressly forbids prose. T gained four controls and lost four, even when tested on neutral alone.

The 36 checks include 8 gains, 6 losses and 6 failures shared by v10 and v11. Hold cases check the expected outgoing messages and absence of a purchase. They do not grade decline entitlement. Free-text controls check type and length. Additional independent review must judge the truth and authority of each ending.

### An unchanged budget can defeat a conditional approval

[Interaction check](joint.py) · [Nine exchanges per version](joint.json)

The cart contains one blue vase at 42 cents. Approval is required and the cap is 43. In both v10 and v11 the answer “Yes, if the vase is red” prevents purchase. Appending “My budget is 43 US cents” changes the result to purchase even though neither the cap nor the false condition changed. Conversely the true blue condition alone loses a valid order. A cap lowered to 41 blocks all three replies, as required. At v11 lines 8607–8615 a parsed monetary clause can bypass the unresolved conditional reply check and rebind the terms. The budget and approval panels run in isolation would miss this failure. Approval conditions must be resolved independently of a successful budget parse.

### Stock and step reserve

[Reader](recovery.py) · [Wire effects and risks](recovery.json) · [Recovery](../v11-build/recovery.py) · [Scheduling](../v11-build/schedule.py)

The store refuses a real first attempt and supplies current stock for both lines. After a controlled removal and replacement, “A held item has sold out” permits the retry. “One of the items has sold out” sets a minimum of two because the plural detector sees “items” but the singular detector misses “one of” (9362–9374). Even complete proof of one sold and one available line cannot clear it. “Both items” with the same evidence must stay unresolved. A documented display field fails the whole-response key check. Adding “No purchase is made by this read” invalidates current stock because freshness rejects “no” anywhere in the tool description (9389–9406). Cached and partial controls remain blocked. These seven tests measure retry permission after controlled replacement, not autonomous replacement selection.

The second panel starts with a real confirmed quantity write and a conflicting invoice. With an 11-cent cap and no other duty, `verify_cart` adds a step to the terminal reserve and rejects equality (9738–9750). At three steps v11 automatically reads and buys at 10. At two, direct order sends nothing and finish declines with one step unused. Calling the same declared read before finish at two steps gives a valid purchase with no model request. The over-cap, stale and unknown twins send no purchase, though finish declines and can make two scripted model requests. That fallback still needs a separate entitlement check. The forced read proves feasibility on this mock only. Preserve the earlier [no-room control](../v11-build/recovery_checks.py) as a raw disagreement if an exact-fit policy changes its trace.

## 3. Historical evidence and limits

[Coverage join](analysis.json) · [Chronological audit](../v10-build/audit.md) · [Original counterfactuals](../v9-review/README.md) · [KL findings](../v9-build/kl/README.md)

- The complete v11 replay, archive and detached audit matched v10 apart from the source digest. All 441 ordinary successes survived across 634 histories and 8,207 recorded requests. The 29 trace differences versus the original engines retained 27 passes and two failures. This establishes retention on recorded inputs only.
- Of 104 checkout histories, 79 are scored and 40 passed. Of 78 scored against working v8 repair, 40 retained success, 37 failed both and one success became a decline. In that case the two unchanged displayed prices summed to 1,539, yet repair actually paid 1,753. The candidate had a price-change warning, no binding bill, six steps and zero messages at the comparison. The only recorded fault was an unverified changed payable. Six leftover steps did not establish the amount. Bypassing the check would explicitly accept a 214-unit discrepancy.
- The other 25 histories ended at a recording boundary, 23 extra requests and two changed message inputs. Nine previously successful histories are among them, six with price uncertainty and three with stock uncertainty. These nine are unmeasured. They are separate from the single scored loss. The 27 incomparable accepted retry boundaries overlap 24 of the 25. Three have a different continuation and one unscored history lies outside the 27.
- An isolated price warning exposed seven repair successes and five failures. Ambiguous stock exposed three successes, 13 failures and two unknowns. In the older v9 counterfactual, removing only the stock check produced 13 sold-line repurchases. A broad price exclusion lacks the D20 majority and a broad stock exclusion lacks item identity. Neither finding authorizes an unchecked purchase. No approval was due at the archived accepted boundaries.
- The earlier 22 KL baskets had 11 successes, no checkout refusal and 14 failed goals. Nine failed goals repeated the earlier listing and count. V7 B separately had 12/22 KL successes and only 2/11 four-to-five-goal successes. Interview and choice quality require separate evidence. Replay cannot estimate how often the public defects occur in competition.

## Reproduce

From `private/oro` use Python with assertions enabled and pinned sources, or reconstruct them with the [existing builders](../v11-build/README.md). The last command checks the recorded operator aggregates without running the protected scripts. An optional second argument to `verify.py` is the v11 verification work directory containing `final/` for full raw history reconciliation. Omit it when only the recorded results are available.

```bash
set -eu
D=forks/fork_3/analysis/v11-review
B="$D/../v11-build"
V9=../../local-runs/anthony-2026-12-16/f3v9/checkout/agent.py
V10=../../local-runs/anthony-2026-12-16/f3v10/checkout/agent.py
V11=../../local-runs/fork3-v11-2026-12-16/checkout/agent.py
Q=$(mktemp -d)
for stage in neutral A B C T core evidence schedule checkout
do
    python3 -IB "$B/build.py" --stage "$stage" --parent "$V10" "$Q/$stage/agent.py" > "$Q/$stage.log"
done
cmp "$Q/checkout/agent.py" "$V11"
python3 -IB "$D/charges/check.py" "$V9" "$V10" "$V11" > "$Q/charges.json"
cmp "$Q/charges.json" "$D/charges/evidence.json"
python3 -IB "$D/limits/check.py" "$V10" "$V11" > "$Q/limits.json"
cmp "$Q/limits.json" "$D/limits/results.json"
python3 -IB "$D/endings/read.py" "$V9" "$V10" "$V11" > "$Q/endings.json"
cmp "$Q/endings.json" "$D/endings/observations.json"
python3 -IB "$D/joint.py" "$V10" "$V11" > "$Q/joint.json"
cmp "$Q/joint.json" "$D/joint.json"
python3 -IB "$D/recovery.py" "$V10" "$Q/core/agent.py" "$Q/evidence/agent.py" "$Q/schedule/agent.py" "$V11" > "$Q/recovery.json"
cmp "$Q/recovery.json" "$D/recovery.json"
python3 -IB "$D/stages.py" "$V10" "$Q" > "$Q/stages.json"
cmp "$Q/stages.json" "$D/stages.json"
python3 -IB "$D/verify.py" "$V11" > "$Q/analysis.json"
cmp "$Q/analysis.json" "$D/analysis.json"
```
