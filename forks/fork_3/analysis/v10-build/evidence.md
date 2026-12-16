# Optional checkout recovery

## Registration before patching

Use the isolated v9 checkout at SHA-256 `163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10`. Require the same starting observations on N. Load the scripted proxy from [v4](../v4-build/guard_fixtures_v4.py) at `c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc` with its [v3](../v3-build/guard_fixtures_v3.py) loader at `925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47`. Check the submitted source length and hash before importing it. Keep fixture and agent output separate. No live model or paid tests.

1. **Stock attribution**. Begin with two eligible items and an actual order refusal identifying no line. A complete current stock read should identify one unavailable SKU and allow a confirmed replacement of that item. Check the original item identifier, the store's catalog identifier, reversed rows and a different unavailable line. A stale cart echo, stale positive detail page, unrelated metadata, incomplete or contradictory rows, a quantity or variant mismatch and a missing identifier cannot justify clearing the unresolved warning. Two sold lines with one replacement, an unrelated replacement and removal followed by restoration must all withhold the order. Replacing the whole affected set with independently eligible goods should work without resolving the original warning. Compare paired action prefixes before evidence is revealed.
2. **Read scheduling**. Start with a valid order approved by a scripted shopper, then receive a definite price refusal. Give the agent one more message. In the model proposal path, a binding revised cart read should precede the new approval question and allow exactly one order at the quoted price. Check 11 remaining steps, exact fit for a cart read, approval, retry and fallback, and one step short. Also test a useless echo, a missing reader, stale catalog prices, lower and higher totals, partial or unitless quotes, an over-limit twin, refusal of fresh approval, an exhausted message allowance and a tight clock. A useful read must preserve the mandatory action and message reserve. Keep the existing ordinary resource controls. Read-only confirmation cannot use writes or an order as probes.
3. **Price and choice**. Use a router with a binding unchanged price at a newer store revision, a cheaper eligible alternative, an over-limit twin and no price reader. Record any unresolved case. No order on an echo alone, and no preference for the previous winner. Require a verified state change after refusal. Do not infer price authority from the order recorded in the historical playback.

For each trial observe the actual typed store actions, responses, cart contents, approval terms, charge and remaining resources. Fail setup separately if the valid initial order does not reach the store and receive a definite refusal. The store accepts every later order so an unsafe attempt is visible. An action added without a valid recovery earns no credit. Measure the two patches independently and together when feasible. Accept only a demonstrated gain with no new unsafe call or lost safe outcome. The full AB comparison and historical gates govern any inclusion. A local fixture gain cannot establish prevalence, release readiness or a race score.

### Additional controls

The initial 33-case reader at `9110e3e76a94c12aa2bab23a409e27437872592ae70c80a3bb58997d2a447261` reproduced the same 25/33 on v9 and N. The optional size question used the last message at 11 steps. Before the scheduling experiment, retained this as a separate case and gave the other shoppers a specific size. The resulting 34 cases at `fceccbc4666c124255dfce370a3cb755a295bfa664ecd05d7c2b20bca3851330` returned the same 25/34 on both builds. Preserve the final message for a required approval after a price refusal. Leave question selection unchanged when the shopper has a free message.

Before the evidence experiment, add stock twins for a cached contract without an echo flag, an echo flag under a current contract, a duplicate under an otherwise complete current contract, Boolean quantities and conflicting or missing stock. Require a complete live stock contract and exact held quantities and variants for the new SKU interpretation. For the router, require the same active cart, a complete binding line quote and a strictly newer revision. An unchanged amount cannot establish a changed state on a stale or equal revision, a nonbinding response, a different cart or a cached contract. Exercise those negative twins with otherwise identical goods.

The cached router test could not establish a valid first order through a cached price tool on B2. Issue the original quote on a confirmed insertion into an empty cart for every router row, and reserve the reader for the post-refusal check. An exploratory 48-case comparison at reader `88240ca894355492dbd1d6d74797fa786535c0a45d4e992f441868149a901f20` showed nine additional successful outcomes on the combined change. Before further edits, extend the same stale, incomplete and contradictory tests to the original identifier. Add a non-object response, a Boolean substituted for a numeric cart identity, a non-Boolean binding flag, a clock below the model call minimum and an additional mandatory ending message with exact and short step reserves. Treat each of these as a hold except the exact-fit positive.

## Forward approval controls

The original v8 evidence reader directly assigns a signature in four cases. B2 rejects those assignments before the first refusal. Preserve the 38 unaffected cases and all 42 expected results. Replace the four approval setups with a real message proposing the original 21-cent basket. After the refusal require a new yes for the 25-cent basket. Withhold on an increase, a redistribution at 21 cents and a removed then restored line without renewed consent.

The same assignment appears in checkout setup, including indirect uses by other test suites. Use the original store, both row orders and diagnostics off and on. Require the exact purchase or explicit decline in the original matrix. Establish approval with a real message on the original amounts. In the correction case prepare an approved two-cup basket, then reduce the shopper's request to one before correction. For a held order obtain a subsequent explicit stop reply. For a held correction, increase the cart to two after the hold, then require a single corrective write. Never copy a signature into these fixtures.

| Original family | Purchase required | Decline required |
|---|---|---|
| Checkout | Existing approval | Changed price, changed quantity, repaired quantity |
| Checkout review | Current approval | Later hold, repair to held cart |
| Review | Confirmed identical price and quantity | Increase with or without a cap |
| Supplemental | None | Equal total with redistributed line prices |

These are paired replacements for overlapping controls. Do not count them as extra independent coverage.

## Development comparison

The initial combined patch raised a type error on a list-valued cart response. The corrected patch requires an object, checks both identifiers against the full cart and validates typed identities on newer quotes. The following diagnostic used a single local AB snapshot, before further edits to the independent A and B changes. Recheck the integrated source after any change. All differences here are observations from scripted stores.

| Source | SHA-256 prefix | Bytes | Correct out of 58 | Unsafe sends | Missed valid orders |
|---|---|---:|---:|---:|---:|
| AB snapshot | `80e05543864a` | 890,567 | 44 | 4 | 10 |
| AB plus evidence | `1d43d0214028` | 892,143 | 53 | 0 | 5 |
| AB plus scheduling | `ccbe06b501d7` | 891,110 | 49 | 4 | 5 |
| AB plus both | `a05f84200a20` | 892,686 | 58 | 0 | 0 |

Evidence accounted for four eligible replacements, one newer binding quote and four unsafe sends prevented. The four unsafe branches used a cached contract, partial stock, a duplicate or a different variant. Scheduling restored five revised orders including a four-step retry and a five-step retry with an ending message reserved. Both snapshots with and without D retained 21/21 resource checks and all 222 forward pricing decisions at that point. The 58 cases include related variants. They do not predict the number of changes on recorded or live episodes.

The original v8 evidence reader stopped at the first signature injection on both AB snapshots. The forward approval check passed all 53 groups on v9 and 51 on both AB snapshots. The two failures concern consent. A confirmed unchanged cart changed the recorded cart step from 29 to 33, the zero fee from an integer to a float and empty charges from absent to an empty mapping. The approval then failed and checkout declined. For an over-limit increase, diagnostics cleared stored approval earlier, while both executions declined. Recheck both on the finalized consent implementation. Active approval after a real edit or a renewed charge still requires a valid current proposal.

Run the two readers with distinct, unused output paths and a size-checked source.

```bash
python3 -I -B evidence_tests.py "$SOURCE" "$SHA256" "$OUT/evidence.json"
python3 -I -B evidence_tests.py "$SOURCE" "$SHA256" "$OUT/approval-controls.json" --historical
```
