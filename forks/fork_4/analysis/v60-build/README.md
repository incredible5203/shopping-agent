# fork_4 v60 · Build and independent checks

December 20, 2026 · [Confirmed decision](../../update-plan-agent-v60-2026-12-20.md) · [Verification program](replay.md) · [Saved evidence](out/verified.json) · [Local comparison](out/gate.json)

[Source](../../agent.py) at `c2ad204fb9f4805a20635776e743220470338200` implements PT from the [planning study](../v60-plan/README.md), commit `17f7e66054e4c0a1f8742130e6d5e5b218679cf1`. The control is [v59](../../agent_v59.py) at `c6a956ed704ace1adfb85dac81f6ab272b1c11d2`. The approved constructor rebuilt the same trial from v59. Both physical files have 898,951 bytes and SHA-256 `004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8`, leaving 1,048 usable bytes below the exclusive cap. The smallest rollback is the v59 predicate at line 9684.

## Executed change

Of 1,241 class methods, only [CartGate.grants](../../agent.py#L9661) changed. Restoring one conditional in the parsed candidate reproduces the v59 syntax tree. The check still requires a direct verb, a restricted object and punctuation. It also recognizes polite or temporal introductions, “just”, inability, a reference after “agree to”, amounts, transactions and two short temporal endings. It does not grant authority, set a persistent denial, alter the quote or change the reader prompt.

The [entry traces](out/reachability.json) exercise the changed guard from `agent_main` on both files. A qualified refusal followed by “proceed” is held. A statement that the shopper cannot confirm the delivery date retains the valid order. The v59 focused and longer question paths also run. [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) each passed the local static checks against 179 team entries. The counts of distinct peer hashes differ by one because the working fork_5 source changed between scans. No unexplained shared function or paragraph was found. These are local results with a changing comparison set.

## Reproduction on the actual files

For each file, the [store](out/matches-source-STORES60.json), [permission](out/matches-source-PERMISSION60.json) and [duty](out/matches-source-DUTIES60.json) comparisons reproduce all 888 planned records. The repeated episodes inside the interleaving test are not counted as new observations. Inherited inner labels name the test definition. The source path, bytes and artifact digest select the actual code. The panels overlap, so their success counts cannot be combined.

| Comparison | Frozen v59 | v60 | Interpretation |
| --- | ---: | ---: | --- |
| Correct-reader simulations | 17/23 | 17/23 | Includes both supported refusals. |
| Nine reader and loop modes | 90/207 | 90/207 | The weak loop still places 15 wrong orders in 23. |
| Interfaces and budgets | 116/178 | 116/178 | Identical arguments, outcomes, contacts and costs. |
| Conflicting replies on earlier boundary, v59 extension and additional direct sets | 7/15, 5/6, 11/12 | 0/15, 0/6, 0/12 | The 23 changed episodes suppress a purchase at step 19. |
| Purchases after indirect conflicts | 7/12 | 7/12 | Indirect and cross-language denials remain exposed. |
| Simulator credit over 180 permission and delivery cases | 66 | 43 | The mock store awards the item and amount even when the answer withheld permission. Each block costs three steps and eleven model calls. |
| Conflicting second replies on a new quote | 6/6 retried | 0/6 retried | All six lose simulator credit. Eight valid retries and both cancellations persist. The valid first attempt remains. |
| Faulty reader and brief | 4 wrong orders in 24 | 4 in 24 | The seller can still receive an order when no approval procedure was recorded. |

## Independent evidence after fixing the source hash

[Baseline](out/new-v59.json), [source](out/new-source.json) and [distribution](out/new-distribution.json) each cover 84 cases. Both new files match exactly. Eight new direct denials and 18 cases varying steps, contacts, repricing and transport change from at least one transmitted order to none. All 26 end in a decline, with no new error, extra contact or overrun. The other 58 records match exactly, including all six valid qualifications, the nine placement and question controls, and seven unresolved purchases in eight out-of-scope replies. The modified battery request tests the question path only. Its unchanged product oracle cannot prove fulfillment of the new attribute.

**Cost and score.** Raw credit falls from 40 to 26 on this fresh panel. Fourteen affected cases lose a simulator point. Blocking the other twelve changes no score. The observed range is −2 to +3 steps and +4 to +13 model calls. The largest additional modeled cost is 0.019824, above the 0.017 bound for the earlier first-quote panel. That earlier panel still passes its bound. This additional cost is a concrete weakness under restricted contacts. No claim of a live score gain is made.

The [instrumented paths](out/cost-path-source.json) duplicate five actual cases and agree with the uninstrumented actions and results. The [control](out/cost-path-v59.json) bought on the next step. Under v60, the ordinary blocked path consumes two GATE calls and nine LOOP calls after the reply. In the 21-step, one-message repricing case the same two GATE calls accompany eleven LOOP calls. [turns](../../agent.py#L12546) can still request a purchase and set the same line twice. Those operations are absolute quantity writes in the local store. They precede an overview and a decline. Three stalled turns break the loop. [end_episode](../../agent.py#L12519) calls [finish](../../agent.py#L12056), the order gate still fails and [recovery_spent](../../agent.py#L12503) is false. A second work pass consumes three LOOP calls in the tight case and one on the ordinary path. The final decline still runs. This explains the two additional calls. It does not establish that the retries are useful or that repeated basket calls are harmless on other tool contracts.

## Earlier protections and resources

Each [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) suite contains 191 programs. The 146 behavior groups cover 18,328 observations per file. Another 34 compare earlier matrices and 11 cover controls and resources. Both reproduce [68 proposal records](out/panels-source.json), [570 variations](out/fresh-source.json), [request stability](out/repeat-checks.json), direct and grouped transports, fee, seller, mixed basket and receipt cases. The inherited method inventory uses its original historical base. The v59 comparison separately verifies the single changed predicate. The proposal reader adjusts diagnostic source coordinates only after checking corresponding instructions.

[Integrated](out/integrated-source.json) and [direct](out/history-source.json) histories retain 703 and 578 runs per file, including costs and actions. In 540 integrated singles there are 331 correct orders, 88 supported declines, 115 missed purchases and six unfinished episodes. The [archived replay](out/receipts-source.json) matches the [earlier detailed record](../v58-build/out/receipts-source.json) with 65/74 complete episodes and 1,146/1,254 requests. Reuse stops at the first changed request. The remaining nine tails are unknown.

Both rounds of [inherited resource checks](out/timing.json) have no review flags. In the [first](out/clock-busy.json) and [second](out/clock-repeat.json) paired measurements, 12 rotations each cover eight decisions on the frozen v59 control and each physical file. The median wall-time deltas range from +1.948 to +3.429 ms per decision, with CPU medians from −0.001 to +0.276 ms. The same outcomes and the 20 ms review threshold hold in each comparison. These measurements on a busy machine do not predict hosted latency.

No hosted inference, paid evaluation, submission or release. Preserve the existing hold. A local originality result cannot establish future server acceptance.
