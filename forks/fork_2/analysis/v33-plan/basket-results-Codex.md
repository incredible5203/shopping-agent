# Basket acquisition, proof and ranking on frozen v32

December 17, 2026 · [Trial design](basket-protocol-Codex.md) · [Decision probes](basket-evidence-protocol-Codex.md) · [Checks](basket-check-Codex.json)

**Exclude both optional scheduling changes.** Preferring a shelf with visibly different values or moving a varying property to the front can uncover a requirement. Those same policies can suppress the only question that reveals there is no suitable product. Even the arm with a net gain lost two previously correct refusals. The authority changes under separate review cannot supply an unasked fact.

## How the functions interact

1. [Contact capacity](../../agent_v32.py#L2086) subtracts held, order and choice reserves. [The interview](../../agent_v32.py#L8072) first services [mandatory choices](../../agent_v32.py#L7904). An unresolved choice can end the interview before any discretionary question. It can also prevent a cart action, closing attempt or proven fallback. Reassigning an optional contact cannot fix a missing mandatory owner or choice.
2. [The shelf table](../../agent_v32.py#L3727) sees full details in observation order. [The owner resolver](../../agent_v32.py#L3966) binds each shelf to an item. [The planner](../../agent_v32.py#L8418) combines model suggestions, hints and shelf evidence. [The existing shelf ordering](../../agent_v32.py#L8539) already tests several conditions on coverage, variation and dominance. The experiment asks whether placing any property with differing observed values first would help under scarcity.
3. [Lane initialization](../../agent_v32.py#L8277) establishes property ranks, used fields and findings. [Owner scheduling](../../agent_v32.py#L8284) first considers prior findings and turns, then owner order. [Sending](../../agent_v32.py#L8311) prioritizes a follow-up. [Reply processing](../../agent_v32.py#L8213) counts the contact even when the answer only concerns pacing. [Settlement](../../agent_v32.py#L8334) then queues the first field for that owner. Moving either the owner or the first field can change two consecutive contacts.
4. [Adoption](../../agent_v32.py#L8728) changes [active requirements](../../agent_v32.py#L3547). This can initiate more value searches and change the [candidate pool](../../agent_v32.py#L14093), cart writes and final cost. A direct budget reply follows [a separate path](../../agent_v32.py#L2587). Proof has no field to test when a buyer was never asked. The earlier [first-edit audit](../v32-plan/basket-results-Codex.md) found all eight hidden misses already passed the active proof. Five had no contact on that owner and three were asked about different fields.

## Controlled comparison

[The transformations](basket-Codex.py) operate on temporary copies. A layout control removes 400 blank lines before methods and has the same Python syntax tree as v32. The owner trial stably moves items with at least one visibly varying planned attribute first. The property trial stably advances varying fields within each item's list. Both apply only to multi-item requests with fewer free contacts than items and no process requirements. Layout alone is a size control for these diagnostics. No packaging or deployment is proposed.

The [new shop](basket-stores-Codex.py) has a black sweater, a white towel and two grey kettles with different finishes. It fixes the property plan, scripts the shopper and the answer reader, and uses the real interview, grounding, searches, cart operations, direct checkout and forced finish. Each of 19 scripts runs through both exits. The customer discloses a preference only if the corresponding product and field appear in the question. These comparisons measure controlled effects under a fixed opening. They do not measure how often a model would select those questions.

| Policy | Correct / 38 | Gains | Losses | Matching lines / 66 purchasable | Missed refusals | Shop actions | Reader attempts | Simulated cents paid |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v32 | 28 | 0 | 0 | 56 | 0 | 198 | 48 | 52,424 |
| Layout only | 28 | 0 | 0 | 56 | 0 | 198 | 48 | 52,424 |
| Owner | 22 | 2 | 8 | 58 | 8 | 210 | 46 | 71,490 |
| Property | 30 | 4 | 2 | 60 | 2 | 208 | 46 | 57,208 |
| Joint | 28 | 10 | 10 | 66 | 10 | 228 | 46 | 76,294 |

Every arm used 50 contacts and terminated within the original limits. Scripted model cost was 0.0192 for v32 and layout, 0.0184 for each changed policy. The 66 positions belong to 22 routes where a complete purchase was possible. The other 16 routes required refusal. All arms retained the 44 earlier choice and approval outcomes and the entire 24-path optional-interview panel, including its eight misses. [The receipt records](basket-stores-Codex.json) report the payment check against explicit cancellation and spending limits separately from the hidden requirement check. No new explicit spending or cancellation violation occurred. Each lost refusal was an incorrect purchase under an undisclosed requirement.

- **Owner and property interact.** When the sweater ranked first and the finish ranked fifth for the kettle, neither change alone found satin with one contact. Together they exposed the preference and switched the glossy kettle to satin, raising the basket from 2,382 to 2,387 cents. An indistinguishable opening with a buyer who needed a purple sweater lost its correct refusal. The same combined question skipped the color requirement and bought the black sweater.
- **Property order alone can lose a win.** With the kettle first and two contacts, a pacing objection queued another question on the first property. Color first exposed a need for yellow and correctly stopped purchase. Finish first elicited no preference and the agent bought grey. The reader and the downstream proof were unchanged.
- **Reserved contacts and safety remain separate.** Zero discretionary contacts and three available contacts retained identical outcomes. Both cancellation and the recognized 1,500-cent reduction blocked payment. The earlier [unrecognized reduction](../v32-plan/basket-final-Codex.json) still permitted a 2,401-cent payment under the original wording. Changes in question order cannot establish a safe rule for interpreting money.

## Historical exposure

[The exact archive rerun](basket-history-Codex.json) matched all 14 native v29 baskets on v32, including 288 requests, 1,220 actions, every routed question, the first edit per judged line and its active requirements. Two instrumented declines differed only in an internal event counter. Twelve histories initialized optional lanes, eleven met the intervention condition and two never reached lane initialization. The first reporting pass compared in-memory follow-up tuples with archived JSON arrays. The final rerun serialized the candidate observations before comparing them to the unchanged archive.

The layout and owner-only arms each reproduced 14 of 14. The property and joint arms each reproduced nine. Both disturbed the same five prefixes, including three fully credited four-line purchases, one partial six-line purchase and one six-line decline. The first mismatches were store actions or observations after 16, 16, 35, 29 and 27 matching actions respectively. No verdict is assigned beyond a divergence. The historical owner arm's lack of visible change gives no assurance on the new stores.

## Why fallback proof runs out

[The frozen-v32 diagnostic](basket-evidence-Codex.json) covered all twelve uncredited declines, five correct declines and five fully credited baskets. The uninstrumented v29 and v32 runs agreed on 572 model requests and 1,259 actions. Four instrumented choice histories changed an internal event counter only. [The probe](basket-evidence-Codex.py) inspected copies at the actual fallback calls and immediately before the final store action. The first failing condition was counted once per named listing, in helper order. Each reconstructed survivor set matched the helper. These are isolated per-owner checks with zero other-item cost. Passing this check does not prove affordability of the entire basket or approval to purchase it.

| Declines | What was missing before the ending | Implication |
|---|---|---|
| Before checkout, six products | With 51 actions left, [fallback](../../agent_v32.py#L14480) encountered an empty pool for item four. Of 48 named jam listings, 33 lacked full detail and 15 failed the large-serve requirement. The shadow scan also found item six empty. Of 45 named shoes, 35 lacked full detail, two exceeded the item cap and eight failed fastening. | A short-circuit hides later blockers. Finding a jam alone would still leave no strictly proven shoes. |
| Four mandatory choices | All four still had a pending choice. The six-product K6 fallback with 126 actions left lacked both sugar-free cola proof and polyester shirt proof. The event counterpart also lacked shirt proof at the final action. One ordinary footwear decline still had a nonempty pool. | Separate eligibility for a question from eligibility of a listing. Additional cart proposals can revisit both failures without acquiring evidence. |
| Three budget reductions | All six opened sneakers and all four opened dining sets exceeded the total limit. Ten and 21 named alternatives respectively lacked full detail, with 11 and 13 actions remaining at fallback. For the cardigan, 24 lacked full detail, four exceeded the limit and 12 failed active fields. Only one action remained. | The first two cases justify investigating price information before selecting detail reads. Unopened counts alone cannot justify an extra call or establish a cheaper match. |
| Four stock declines | All four had pending state at exit. Three had an empty owner pool. The hoodie history still had one strictly proven option at 3,353 cents and pending state. | A proven option does not settle a pending store change or resolve a separate cart veto. Preserve [refresh](../../agent_v32.py#L14455) and recheck the store and buyer after any write. |

All five correct declines had an empty pool at the last action. **Three of five fully credited baskets also had an empty pool for at least one owner at checkout.** [The successful lines](../v32-plan/basket-history-Codex.json) expose different sources of uncertainty. Shoes had an active `fastening: slip-on` requirement while the evaluator saw `closure = slip-on`. Jam used `type: large serve pack` while the evaluator saw `pack_type = large serve`. The credited shirt had a polyester requirement and no direct evaluator fabric value. These observations rule out making the fallback's strict proof mandatory on every purchase. An empty strict pool can also occur on a successful order.

[Eighteen fresh evidence probes](basket-fields-Codex.json) isolated three stages. The first preflight failed even on a matching single field. That case remains in the panel. [Fact extraction](../../agent_v32.py#L1486) requires at least two scalar entries in the selected nested block. A single correct attribute did not establish a full record in any of the three stores. Adding an unrelated origin field made all three exact properties pass. Then changing only the property name removed [strict evidence](../../agent_v32.py#L12068) in each store. Changing only the jam value from `large serve pack` to `large serve` also removed proof while retaining the exact field. Accepting a wanted value from any property would fail six adverse cases, including a carrying case closure and a shirt lining. This supports separate studies of source completeness, field mapping and value equivalence. The probes did not attempt checkout or establish the historical grader's rationale.

## Decision boundaries for other failures

[The single-item decision records](../v32-plan/decisions-Codex.json) distinguish two kinds of price failure. In the ordinary cardigan history, the model removed a proven 2,290-cent cart line with four actions remaining and selected a 4,290-cent line. At checkout only two actions remained. Two writes and checkout no longer fit. The intervention point for a future experiment is the proposed removal, before [cart dispatch](../../agent_v32.py#L2301). Revalidate owner, quantities, buyer changes, complete quote, evidence, approval and remaining actions. A comparison that cannot verify these facts must preserve the proposed switch. Require fresh receipts for both a harmful reversal and a legitimate revision. Never automatically order an older item.

The three inferior stock replacements paid 330, 4,161 and 2,648 cents. Each price was the current proven minimum in a pool of one, two or three items. [The historical catalogue study](../v32-plan/singles-results-Codex.md) found no surviving empirically positive alternative in the six missed stock-affected singles. All eight credited stock-affected singles had another visible positive. Labels are incomplete and unavailable to the agent. Sorting these same pools again cannot establish a better replacement. Future candidate-discovery tests must verify availability after the last edit and preserve the original [objective review](../../agent_v32.py#L12815), checkout refresh and refusal capacity.

The [mandatory choice audit](../v30-plan/choice-results-Codex.md) separates 69 blocked proposals across four uncredited histories. Fifteen had no supported question field, eight lacked fastening evidence, nineteen lacked dietary evidence and 27 lacked a bound owner. These are counts of attempts. The original trace establishes an upstream invitation-to-duty conversion in one case. A general fuzzy owner rule can bind the wrong item. Test invitation provenance first, then unambiguous owner binding and only then field availability. Retain the timing and refusal checks, including underspecified groups and short budgets.

## Next decision gates

1. Retain the current owner and property ordering. Before another trial, distinguish a missing field from uniform observations and from an incomplete sample of products. Require fresh benefits on both differently ranked properties and uncontacted owners, no new wrong order in the 16 refusal controls, preservation of all 44 choice cases, no increased work on prior wins and unchanged held reserves. Reject a policy that infers buyer importance from variation alone.
2. Measure the first empty pool and the remaining owners separately. Test one bounded detail read only where price, stock and ownership are already supported and there is time for every required write, review and safe finish. Compare to the same budget with no additional read. Require actual new eligible evidence and a correct terminal outcome, including on unavailable and price-change controls. Preserve every prior correct decline.
3. Verify a field mapping independently of value equivalence. Require a traceable product attribute and reject conflicting values, packaging, accessories and withdrawn requests. Compare exact, alternative, missing and contradictory records at the start, after a partial refresh and after the final write. Require affirmative evidence for every mapped acceptance. No sparse-record loosening, extra contact, ranking rewrite or mandatory-proof expansion qualifies from this experiment.

## Reproduce

Run from `private/oro` with CPython 3.12 and assertions enabled. Keep the Git control, original local archives and earlier committed records available. No provider access is needed.

```bash
set -euo pipefail
L=forks/fork_2/analysis/v33-plan
N=../../local-runs/fork2-v29-2026-12-17/paid
python3 -IB "$L/basket-stores-Codex.py" | cmp - "$L/basket-stores-Codex.json"
python3 -IB "$L/basket-fields-Codex.py" | cmp - "$L/basket-fields-Codex.json"
for n in history evidence
do
    python3 -IB "$L/basket-$n-Codex.py" "$N" | cmp - "$L/basket-$n-Codex.json"
done
python3 -IB "$L/basket-check-Codex.py" | cmp - "$L/basket-check-Codex.json"
```
