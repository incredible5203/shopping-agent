# Root causes of the remaining fork_3 v8 checkout regressions

December 16, 2026 · [Recovery build](../../build-log-agent-v8-recovery.md) · [Case index](out/summary.json) · [Reproduction](#reproduction)

**Decision.** Keep the recovery candidate isolated. The strongest confirmed
defect is a conflict between a quantity-specific cart price and a later
catalog price. It explains one of the two completed losses and five of the
32 unmatched histories. The independent interface regression starts in
the shared ending classifier. Removing either protection wholesale also
restores unsafe behavior.

All experiments used recorded or scripted responses and cost $0 in new
inference. The working agent, distribution and frozen v7 B did not change.
Agent line numbers below refer to the recovery [build](../v8-recovery/out/build.txt)
at `d86e35a34`, SHA-256 `edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938`.
The reference is the repair at `4de23a356`, SHA-256
`65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2`.

## Where the behavior first changed

| Finding | Earliest relevant change | Decision in the generated candidate | Evidence |
|---|---|---|---|
| A valid cart price loses authority | `e81656013` added a second price record and required equality with the mutable listing | `absorb` 6075, `price_of` 6224, `requote` 9293, `checkout_risks` 9333–9335 | [Completed losses](out/prices.json) and [full receipt intervention](out/divergence.json) |
| The new amount is invisible | The replica changes the cart line at the first checkout. The new price check needs evidence of movement | `verify_cart` 9299–9321 and `checkout_risks` 9334 | [Store event](../../../../tests/r20_replica_world.py#L1467-L1495), [price handling](../v8-recovery/price.py#L38-L56) |
| An anonymous stock warning remains unresolved | `900337dca` retained warnings and `3487f8899` added line attribution. The replica keeps the sold ID in the event label | `stock_warning` 9236–9245, `fresh_evidence` 9281–9285, `checkout_risks` 9329–9330 | [Stock logic](../v8-recovery/stock.py), [event grading](../../../../tests/r20_replica_world.py#L1685-L1696) |
| A request diverges before the final order check | `900337dca` introduced a nine-step threshold. `1f1793001` made the other condition depend on active risks | `run_calls` 11914 | [Preflight condition](../v8-recovery/refine.py), [four request changes](out/divergence.json) |
| Valid declines turn into stops | `900337dca` changed shared role classification. `d86e35a34` extended the recognized modes | `ending_args` 11596–11623, `ending` 11625–11633, `finish` 12351–12352, `act` 5717 | [Classifier](../v8-recovery/transport.py#L86-L123), [independent counts](out/final_ablation_no_action.json) |

## 1. Two completed orders became declines

The [104 checkout-event histories](../v8-recovery/out/archived.json) have 71
comparable pairs. Of these, 35 remained correct, 34 remained incorrect and
two changed from correct to incorrect. One previously unscored history became
a scored failure. The other 32 have no candidate verdict. Both completed losses
had one reason in the final check, `verify the changed amount payable`.
Neither had an outstanding approval duty. Both had time for additional actions.
The scalar agent budget was empty in both cases. The underlying requests had
separate **per-item limits**. All amounts in this section are US cents.

### Router in v6/KE2

At step 57 the router price rose from 1,070 to 1,284. The shopper's router
limit was 1,500 and the objective included finding the cheapest suitable router.
The post-refusal pages at steps 58–59 still quoted 469 for the shoes and
1,070 for the router. No read-only cart tool or fresh receipt established the
new router price. The guard saw no change across the affected items. Both
verification calls at step 62 used zero actions. With six steps left the
agent declined at step 63.

The replica [updates the trolley](../../../../tests/r20_replica_world.py#L1486-L1488)
while [product detail](../../../../tests/r20_replica_world.py#L1302-L1311)
comes from a separate catalog record. This is a property of the replay store.
The event label tells the evaluator the amount. The agent did not receive it.
A diagnostic that preferred quantity-specific cart quotes still declined.
Suppressing the price check recovered the original 1,753 order, with all
12 requests matched. That establishes the blocking branch. Affordability
alone cannot prove that the router remained cheapest. There is no evidence
here that an exploratory quantity write would be safe.

### Shirt in v7C/KE3

| Step | Evidence and state |
|---:|---|
| 74 | The shirt price rose from 123 to 148 under a 396 item limit. |
| 76 | A real cart edit returned one shirt at 148 and a basket total of 925. Both the listing cache and event quote held 148. |
| 77 | A product page returned 123. `requote` preserved the cart quote of 148, but `absorb` wrote 123 to the listing cache. |
| 79 | `price_of` returned the cache value. The equality check discarded the 148 quote. The model path and direct path both blocked. Three verification calls used zero steps. |
| 80 | The agent declined. The earlier order included the same three items at 925. |

The cart quote survived in memory. The final check made its validity depend on
a lower-authority source. With the original veto in place, reading the matching
cart quote only during `buy_faults` restored the exact order and matched all
25 model requests. Changing the cache earlier instead changed request 24 and
left that experiment unscored. [Full traces and controls](out/prices.json)

### How often this conflict occurs

[The same diagnostic across all 104 histories](out/divergence.json) used only
prices already visible to the agent and matching held quantities. It preserved
35 previous passes and recovered the shirt order. Five previously unmatched
histories also completed, four correct and one incorrect. Scorable histories
rose from 72 to 77 and observed successes from 35 to 40. Only **one** of
those five additional observed successes was a gain on a previously scored
pair. The other 27 histories stayed unscored. This test does not validate
arbitrary receipt age, variant, currency, fees or shopper approval.

## 2. Why the 32 replays stopped

The [strict reader](../v7-build/playback/playback_v7.py#L101-L120) returns
a recorded reply only when the entire request matches. The 32 stops comprise
28 extra requests and four changed requests. All 32 occur in the model path.
Thirteen of these histories were previous successes. They are open outcomes,
not measured losses.

| First cause of the unmatched request | Cases | Prior successes | Observation |
|---|---:|---:|---|
| New cart quote contradicted by a later product page | 5 | 4 | All five retained a matching quantity. Preferring that quote restored all five reference traces. |
| Complete but unchanged prices | 6 | 3 | Every affected line had a quote. None established the reported move. |
| Incomplete prices | 4 | 2 | At least one affected line lacked a post-event quote. |
| Stock warning without an identified line | 13 | 3 | No notice named the ID or full item name. The one post-event detail read for the sold item still showed available in every case. |
| Fewer than nine steps before a reread | 2 | 0 | Five and seven steps remained. Removing just the threshold restored both traces. |
| Active risk suppressed a reread | 2 | 1 | Eleven steps remained in both cases. Restoring the read changed both paths. One then reached a later extra request. |

For the first 28, `run_calls` checked twice at lines 12095 and 12100,
with `buy_repair` in between. The second failure returned a tool message
and continued the loop at 12103–12104. The next `think` call had no recorded
reply. Each had one local purchase block. Suppressing only the new vetoes
inside `buy_faults` allowed all 28 to finish the recording. Only six then
had the original store trace. Restoring the original preflight read as well
matched all 32 reference traces, including **ten known repurchases of sold
lines**. This experiment diagnoses the divergence and is unsafe to deploy.

The last four stopped before a local purchase block. The input changed in
`messages` after the omitted reads. The budget-down case changed a tool
message in the main loop, and the other three changed the cart judge's input.
See the exact IDs in the [cause index](out/summary.json) and the request
numbers, caller lines, before/after reads and intervention results in the
[replay ledger](out/divergence.json). A fixed transcript cannot tell us what
a fresh model would have answered.

The [D20 audit](../v8-recovery/out/veto.json) also shows the cost of a broad
veto. Unresolved price flagged 12 prior passes against six failures. Ambiguous
stock flagged 13 failures, three passes and two unknowns. These are exposures
on prior orders. They overlap the replay population and cannot be added to
the loss counts.

## 3. Shared ending tools account for the interface regression

The independent operator compared the same 360 protected pairs per script.
Each script changed 15 verdicts against the repair. Eight correct declines
and seven wrong declines became stops. The no-action script fell from 310
to 302 correct, and the one-search script from 451 to 443. The one-search
script's 203 purchases, including 62 wrong orders, did not change.

| Offline intervention | No action, changed verdicts / 720 | One search, changed verdicts / 720 |
|---|---:|---:|
| Original transport stage alone | 15 | 15 |
| Remove the ending changes from that stage | 0 | 0 |
| Final recovery build | 15 | 15 |
| Use fixed arguments only to construct the ending call | 15 | 15 |
| Use fixed arguments only to classify its role | 0 | 0 |

[Early no-action](out/ablation_no_action.json) · [Early search](out/ablation_supplemental_read_only_search.json) · [Final no-action](out/final_ablation_no_action.json) · [Final search](out/final_ablation_supplemental_read_only_search.json)

The earliest transport comparison also tested the delivery loop, interviewer
lock and outer dispatch guard separately on the no-action script. Restoring
each independently left all 15 changes. The final tests altered one condition
at a time in `ending_args`. Switching the classification source removed the
regression. Construction calls the classifier, so the role decision also
affects which arguments survive construction.

[Independent public probes](out/public_modes.json) demonstrate a precise
failure path. The shared tool expects exactly one recognized positive and
negative enum value or a recognized purchase Boolean. A clearly declared
decline can be lost when the opposite buy alias is unfamiliar or has two
valid values. A Boolean whose positive meaning is decline also falls outside
the rule. In five constructed schemas the classifier lost a supported decline.
Four required-field calls stopped in argument shaping. The optional case
reached dispatch with empty arguments. Direct valid decline calls in those
five schemas also stopped at dispatch because the role was unresolved.

This localizes the protected regression to a code branch. Only aggregate
results were available. The private schema forms remain unknown. The five
public examples do not identify the protected cases.

A blanket fallback to model-supplied arguments is unsafe. In [80 public
controls](out/public_role_counts.json), the final code passed all 80.
Both diagnostic variants passed the 40 correctly labeled pairs and failed
all 40 reversed pairs. In each variant 20 intended declines sent purchase
operations to the mock store and 20 intended purchases sent declines.
Distinct values alone do not prove which one authorizes a purchase.

## Scope and next decision

The original 36 controlled cases still include 12 foregone orders, eight
with two steps and four in the long no-page condition. Only two formerly
successful finish orders were lost in that matrix. The 13 expected missing
endings in each expanded suite came from one-step, forced exhaustion and
last-step refusal controls. These synthetic cases are separate from the
recorded losses and the protected stops. The historical KL result remains
11/22. Its original run had no checkout refusal.

Prioritize a single payable-price interpretation at final validation, including
the existing quantity and approval checks. Keep unresolved prices separate from
contradictory catalog data. Require independent operation semantics for a shared
decline. Preserve the refusal and duplicate-order safeguards. Reassess
unmatched requests with fresh matched evidence before making a score claim.
No agent change, paid evaluation, freeze or upload was part of this analysis.

## Reproduction

Run from `private/oro` with the original local CE recordings. The scripts use
the historical reader and verify the source and cell digests. The interface
operator supplied aggregate counts only. The local verifier regenerates the
diagnostic source hashes and checks those counts against the frozen manifest
and adapters. It never opens protected inputs.

```bash
set -eu
D=forks/fork_3/analysis/v8-recovery-rca
M=forks/fork_3/analysis/v8-recovery
W=$(mktemp -d)
git show 4de23a356:forks/fork_3/agent.py > "$W/base.py"
python3 -I -B "$M/build.py" "$W/candidate.py" > "$W/build.txt"
cmp "$M/out/build.txt" "$W/build.txt"
python3 -I -B "$D/prices.py" "$W/candidate.py" "$W/prices.json"
python3 -I -B "$D/divergence.py" "$W/candidate.py" "$W/divergence.json"
python3 -I -B "$D/public_modes.py" "$W/candidate.py" "$W/base.py"
python3 -I -B "$D/build_final_ablations.py" "$W/base.py" "$W/candidate.py" "$W/controls"
python3 -I -B "$D/public_role_controls.py" "$M/modes_check.py" "$W/controls" "$W/public_role_counts.json"
python3 -I -B "$D/verify.py" "$W/candidate.py" "$W/base.py" "$W/summary.json"
for report in prices divergence public_role_counts summary
do
  cmp "$D/out/$report.json" "$W/$report.json"
done
```
