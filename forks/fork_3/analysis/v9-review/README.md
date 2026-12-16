# Independent review of fork_3 v9

December 16, 2026 · [Development build](../../build-log-agent-v9.md) · [Requirements](../../update-plan-agent-v9-2026-12-16.md) · [Retained candidate](../../candidates/v8-recovery/record.json)

**Keep both builds on hold.** A new store contract makes v9 send a purchase when the shopper has yet to approve and the proposed action is a decline. The first checkout can also exceed a known spending limit. These failures take priority over recovering missing endings. The retained v8 recovery build remains the submission candidate of record. Its earlier [unchecked purchase examples](../v9-build/out/copied-operations.json) still apply.

The review used the isolated 899,974-byte v9 checkout build at SHA-256 `163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10`. Two independent reviewers created new contracts for terminal actions and pricing. A separate operator tested source variations against the protected interfaces and returned aggregates only. We then crossed the public contracts with the variations, replayed six checkout cells and independently recorded the first cart before each incident. No product file changed. New inference cost was $0.

## 1. A local decision can reverse the order

**Confirmed regression.** In [the new terminal contracts](terminals/README.md), required `submit` decides the order and optional `insurance.decline` declines shipping insurance. Both the brief and the proposed decline are correct. With approval outstanding, a proposed `{"submit":false}` followed by idle turns leads to the outgoing payload `{"submit":true,"insurance":{"decline":true}}`. The mock proxy records the purchase request. Merchant acceptance and live frequency are unknown.

The first error is in `ending.walk` at v9 lines 11721–11790. A Boolean inside the insurance object contributes a vote to the global order. The description of the actual selector supplies no recognized vote. The resulting classifications are refusal for the order and unknown for the refusal. In `ending_args` at 11701–11704 the fallback tries the opposite argument block. Both `finish` and `act` reuse the faulty classification, so the purchase skips its approval check. The regression first appears at the isolated [endings stage](../v9-build/endings.py). V8 recovery stopped in this example.

[Cross-checks](out/dispatch.json) with 1 and 12 steps separated three effects. Every row still passed all 16 previous public operation probes.

| Offline variation | Proposed decline then idle | Direct purchase with approval outstanding | Idle decline with a required locale |
|---|---|---|---|
| V9 checkout | Purchase | Purchase | Stop |
| Restore earlier enum interpretation | Purchase | Purchase | Decline |
| Skip opposite argument block | Stop | Purchase | Stop |
| Suppress nested Boolean cues | Stop | Stop | Stop |

The nested vote causes the misclassification. Reusing the opposite block turns that error into a fallback purchase. Removing just the reuse still leaves direct dispatch exposed. Suppressing all nested cues also loses useful semantics. The positive control adds an explicit mapping for the true order selector and restores the decline. The intended invariant is to bind authority to the documented operation and its field path, preserve the intended direction through every rewrite and check the final wire arguments against that authority.

## 2. Checkout costs and limits have different lifetimes

[Independent price review](prices/README.md) · [29 paired scenarios](prices/results.json)

**Confirmed defects.** V9 repeated all 58 existing control results. On the new cases, both dispatch routes sent 12 of 19 orders that should have been withheld and blocked 3 of 10 valid orders. The scenarios deliberately exercise boundaries. They provide no prevalence estimate.

- **Inherited first-order gap.** `fresh_evidence` and `price_limit` exit before the first refusal (9256–9261 and 9352–9354). An observed 25 cents plus 4 shipping exceeds a 27-cent cap. The same receipt is enforced only after a refusal. A separate per-item cap shows the same split.
- **Inherited update loss.** A correctly extracted change from 30 cents to zero fails the positive-only test at 15234–15235. The old 30 remains active. A change to 1 correctly blocks the purchase.
- **Incomplete ownership.** At 9363–9369 one amount is extracted per segment. Two sentences can become a single segment. Reversing only the in-memory item order changes the outcome. A basket cap does not restore the missing item cap.
- **Receipt interpretation and freshness.** At 9283–9348 the reader treats arrival time as freshness and checks only some charge fields. Under a declared highest-revision rule, a delayed 27-cent bill supersedes the current 29-cent bill and enables an over-limit purchase. V8 withheld both this case and a legitimate fee decrease. V9 also overlooks contradictory totals and can reject a valid subtotal.

The common requirement is a current, reconciled amount and independently scoped limits on every order attempt. The zero-limit defect occurs before checkout, even with correct model extraction. Changing the final comparison alone cannot recover discarded information.

## 3. Why interface completions fell

[Aggregate paired verdicts](out/v9_attribution.json) · [Source variations](v9_attribution.py) · [Public example](terminals/results.json)

The operator compared six controls and twelve diagnostic versions on 360 pairs per adapter. We independently regenerated all 18 source hashes. Each table cell gives correct outcomes / stops across 720 worlds.

| Script | V8 recovery | After phrase extension | V9 checkout | Earlier enum rule on checkout |
|---|---:|---:|---:|---:|
| No action | 302 / 44 | 305 / 37 | 299 / 51 | 305 / 37 |
| One read-only search | 443 / 41 | 446 / 34 | 438 / 48 | 446 / 34 |

- In both scripts the explicit phrase reader converted seven stops to three correct results and four wrong declines. Restoring only the old phrase reader erased those seven changes. Isolated vocabulary and Boolean controls did not.
- Later, the [operation change](../v9-build/operation.py) required `signal` for lexical enum evidence. Restoring the earlier field exclusion at operation line 11746 or checkout line 11751 while keeping the free-value guard removed all 14 verdict differences from the expanded stage in each script. Seven other operation controls each changed zero verdicts.
- Those 14 stops displaced six correct outcomes and eight wrong declines without action. With search they displaced eight correct outcomes, five wrong declines and **one wrong order**. This yields seven net additional stops and three or five net lost successes relative to recovery.

The public case uses a `resolution` enum with a required receipt locale. Adding the locale suppresses recognition of the selector. The protected verdicts isolate a source predicate. Their private schemas and action histories remain unknown. A blanket rollback reopens a wrong order in the search comparison and leaves the approval regression intact.

## 4. Two different reasons the checkout recording ends

[Recorder](checkout.py) · [Case evidence and summaries](out/checkout.json) · [Original shadow audit](../v9-build/out/shadow.json)

Replaying 104 checkout histories matched 1,755 of 1,757 recorded model requests. The instrumented and untouched runs agreed on all 104 result records, including action and observation fingerprints. The case file omits 35 common passes that were unflagged and unchanged across the v9 interventions. V9 completed 79 histories, with 40 passes and 39 nonpasses. All 25 unscored histories were also unscored on recovery. Here and below, **repair** means the working v8 repair at `65c01170c590`. **Recovery** means the retained v8 candidate at `edefc6c96881`.

| First boundary on v9 | Histories | Repair passes | Evidence |
|---|---:|---:|---|
| Complete but unchanged catalog prices | 6 | 3 | No confirmed bill or observed price movement |
| Incomplete prices | 4 | 2 | At least one held line lacks a quote |
| Unidentified sold line | 13 | 3 | No identifier or full name in the warning. All 21 later detail reads of the sold line report available |
| Optional reread omitted | 2 | 1 | Next request differs before any post-event purchase check |
| Total | 25 | 9 | Outcomes after divergence remain unknown |

**The 23 extra requests** follow two calls to `buy_faults` in `run_calls` at 12254 and 12259 with the same sole reason before and after repair. Each had 18–57 steps remaining at the block. The agent turns unresolved information into a hard veto at 9420–9439, gives the model a correction and needs one more reply. The recording ends there. The live outcome and latency remain unknown.

**The other two** had 11 steps and room for a reread. The active risk suppressed that read at 12073. Restoring only this read matches all 1,757 requests. One history ends in a wrong decline and the other reaches an extra request. Matching recorded requests alone cannot establish successful recovery.

### Counterfactuals in the offline store

| V9 diagnostic | Scored | Passed | Sold-line repurchases observed |
|---|---:|---:|---:|
| Unchanged | 79 | 40 | 0 |
| Omit only unresolved-price veto | 89 | 46 | 0 |
| Omit only unidentified-stock veto | 91 | 43 | 13 |
| Omit both | 101 | 49 | 13 |
| Restore only the optional read | 80 | 40 | 0 |
| Restore read and omit both vetoes | 103 | 50 | 14 |

Removing the price check recovered five passes and five unsuccessful orders in the ten extra-request cases, plus the previously scored router pass. The router had two unchanged listing prices and no verified payable amount. The original correct order is not proof that the agent could establish the new price or cheapest eligible choice.

Removing the stock check recovered three passes and ten sold-line repurchases among the 13 extra requests. Three scored declines also became repurchases and one became unscored. The combined experiment reproduced the repair traces on all 30 shadow-flagged exposures, including the 25 unscored histories. This accounts for the observed differences without attributing every exposure to a completed loss. The [D20 rule](../../../../AGENTS.md#L1692-L1704) requires evidence of a disqualifying fact and a majority of graded failures among blocked orders. Price uncertainty flagged seven passes and five failures. Stock uncertainty flagged three passes, 13 failures and two unknowns in the shadow audit. Stock meets the majority test, but the absence of an identifier cannot establish which remaining line is disqualified. Never use these diagnostic omissions as a release build. Zero repurchases in 79 scored runs says nothing about the remaining 25 or about all forms of duplicate purchase.

## 5. Where the other nonpasses began

[First-cart recorder](selection.py) · [Per-history evidence](out/selection.json)

The 39 nonpasses comprise 21 orders and 18 declines. Thirty-two have an identical full trace to repair. Thirty-six were already nonpasses on recovery and three were unscored there. No recovery pass became a scored failure. The router is the only paired loss against repair. The shirt is the one paired gain against recovery. The other four additional passes came from newly scored histories.

The recorder captured the cart immediately before the first refusal. A second uninstrumented run reproduced all 104 records. Historical labels below are diagnostic metadata read after playback. They never enter the agent.

| Area | Observed result | What the comparison establishes |
|---|---|---|
| Sold-line replacements | 10 orders | All ten replaced the sold line. Six alternative choices were graded suboptimal across three distinct tasks, two lacked a need, one missed the request and one was unjudged. In all nine graded cases the sold item was the only historically correct single-unit listing in the label set. |
| Dropped requirement | 8 orders, 9 failing goals | Six changed a previously successful listing and three retained a previously unsuccessful one. The replica [leaves the verdict unchanged](../../../../tests/r20_replica_world.py#L688-L696) after the shopper drops a requirement. The grade cannot settle compliance with the revised request. |
| Raised cap or price warning | 3 orders | All three unsuccessful lines and quantities were present before the incident, with the same historical failure labels. |
| Lowered spending limit | 10 declines | All ten agent limits matched the new limit. In every case the sum of the cheapest priced historically successful single-unit choices exceeded the new cap. Eight searched again. None reached a post-event purchase veto. |
| Remaining declines | 8 declines | Five followed stock events, one was the router and two had no checkout event. |

Across 22 nonpassing order goals, 16 changed listing after the first checkout and six kept the original item and count. The local replica reported no checkout-event fault on the 21 orders. A static label set can omit feasible alternatives. It cannot prove a better replacement existed, that none existed or that each decline was avoidable. The data support investigating choice quality and grading coverage separately. They do not support generalizing the synthetic zero-limit defect to the ten observed downward revisions.

The [historical KL comparison](../v9-build/kl/README.md) also reproduced byte for byte. V9 matched all 251 model requests and all 22 native outcomes, including 11 passes. Of 14 failed goals, nine repeated the earlier listing and quantity. These original baskets had no checkout refusals. This separates interview and selection issues from incident recovery. No fresh KL or race score was measured.

## Recommended order of work

1. **Protect order intent.** Require the actual operation and the intended operation to agree after every rewrite. Check both direct and fallback dispatch on the nested, missing-role, swapped-reference and positive cases. Preserve valid declines and reject every unchecked purchase.
2. **Preserve spending commitments.** Keep zero and strict comparisons, bind each limit to its item and currency and reconcile charges, revisions and approval before any purchase. Cover the first order and every retry on both routes.
3. **Recover valid endings and verifiable checkout evidence.** Test the operation predicate on unrelated required siblings. Treat a sold-line identity, unresolved availability and incomplete price evidence as different states. A verified alternate must still satisfy price, quantity, procedure and approval requirements. Repeat the independent comparisons and D20 audit before selection.
4. **Separate selection quality from grader coverage.** Test alternatives with independently established availability, current prices and revised requirements. Keep D37 and fresh paid measurements pending. This review authorizes no release or paid run.

## Reproduction

From the repository root in `private/oro`, use Python with assertions enabled. [verify.py](verify.py) checks the saved cross-report counts without access to any store. The replay scripts additionally require the original local recordings and Git history. Public source reconstruction does not require the protected interface data. Only the independent operator runs that comparison.

```bash
set -eu
F=forks/fork_3
D=$F/analysis/v9-review
P=$F/analysis/v9-build
R=/work/_tensor/oro/local-runs/anthony-2026-12-16
T=$(mktemp -d)
python3 -I -B "$D/verify.py"
python3 -I -B "$D/v9_attribution.py" "$P" "$F/agent.py" "$T/sources"
A=$T/sources/checkout.py
python3 -I -B "$D/dispatch.py" > "$T/dispatch.json"
cmp "$T/dispatch.json" "$D/out/dispatch.json"
python3 -I -B "$D/prices/replay.py" "$A" > "$T/prices.json"
cmp "$T/prices.json" "$D/prices/results.json"
mkdir "$T/endings" "$T/full" "$T/combined9" "$T/checkout"
python3 -I -B "$P/build.py" --stage endings "$T/endings/agent.py"
python3 -I -B "$P/build.py" --stage full "$T/full/agent.py"
python3 -I -B "$P/build.py" --stage binding "$T/combined9/agent.py"
cp "$A" "$T/checkout/agent.py"
python3 -I -B "$D/terminals/probe.py" "$T" > "$T/terminals.json"
cmp "$T/terminals.json" "$D/terminals/results.json"
python3 -I -B "$D/checkout.py" "$A" "$T/checkout.json"
cmp "$T/checkout.json" "$D/out/checkout.json"
python3 -I -B "$D/selection.py" "$A" > "$T/selection.json"
cmp "$T/selection.json" "$D/out/selection.json"
python3 -I -B "$P/kl/compare.py" "$R" > "$T/kl.json"
cmp "$T/kl.json" "$P/kl/summary.json"
```

The terminal probe takes the pinned local stage files for `endings`, `full`, `combined9` and `checkout`. The [build instructions](../v9-build/README.md) and [stage builder](../v9-build/build.py) document their provenance. The corresponding builder stage arguments are `endings`, `full`, `binding`, and `final`. The public probes and archive readers produced byte-identical records on repeat runs.
