# fork_4 v55 implementation and freeze evidence

December 20, 2026 · [Confirmed decision](../../update-plan-agent-v55-2026-12-20.md) · [Reproduction](replay.md) · [Verified manifest](out/verified.json) · [First comparison](out/gate.json)

[Source](../../agent.py) at `9188af8c7c4a3fd704806858e09f0b069af1fbea` implements X from `71e39da6c8bb01a15f363d5d1838db54dc24bc8a` against [v54](../../agent_v54.py) at `90ce7f7229918b88140de5aaeac0c9a3e49c18a0`. The source and [distribution](../../dist/agent.py) each contain 899,969 bytes. SHA-256 is `08cadfbfefd6c5798fa8c40c1b4dfd81e9c2478950ae17de92a7c3108dccf7df`. The change costs 135 bytes, leaving 30 usable under the exclusive 900,000-byte limit. The verifier checks 50 earlier archives and their records.

## Implementation boundary

[Ending.rescue_receipt](../../agent.py#L12684) sets `view_due` to the next expected step for a recovery cart view. For other recovery actions it sets zero. The marker is deleted even if dispatch raises. [Ending.recorded](../../agent.py#L12662) unifies the strict receipt checks used by this reader and the [product log](../../agent.py#L12666). Both require the four keys, exact integer step, two Boolean false flags and agreement with the step and logged row count. The recovery reader additionally requires the expected ordinal and no queued or discarded observations. Observation shape and tool eligibility are still checked by their respective callers.

[Runtime.act](../../agent.py#L2449) records the call and runs any receipt check first. It returns an invalid marked result to the original caller before [basket_effect](../../agent.py#L11233) can update the cart or catalog. It clears the current view, log and consent, sets the view time to −1 and marks the cart uncertain. A step mismatch can still break the session. Existing lines are retained only as unverified history. Clearing consent does not erase the old scope object or grant a replacement. A transport exception cleans up the marker but supplies no result to this branch.

This change does not validate all contents of a correctly numbered reply. It leaves ordinary views, direct reads, edits, payment and closing rules unchanged. Revert all three callers and the predicate together if the changed path loses a verified result, publishes unsupported evidence, leaks a marker or causes an unexplained resource regression.

## Physical comparisons

- [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each run 191 jobs covering 18,328 observations in 146 families, 34 inherited families and 11 controls. The [method index](out/controls-source.json) and its [distribution counterpart](out/controls-distribution.json) are compared to the selected plan. Independent paths also run the [570 cases](out/fresh-source.json), 14 additional families and [68 selected comparisons](out/panels-source.json) against pinned results.
- The [703 normal and grouped traces](out/integrated-source.json) and [578 directly hydrated traces](out/history-source.json) match v54 on both files. In the 540 ordinary cases, 331 orders and 88 refusals are correct, 115 purchases are missed and six tasks remain open. Direct hydration gives 329 correct orders, 88 correct refusals, 117 missed purchases and six open tasks. Group repeats share histories with these cases. No increase in credit was measured. [Archive replay](out/receipts-source.json) matches 65 of 74 episodes and 1,146 of 1,254 requests. A changed request ends reuse of the recorded answers.
- In the [324 recovery checkouts](../v55-plan/out/live-X.json) 198 rejected reads no longer publish a fresh cart and all 18 ordinary purchases succeed. The [168 branch cases](../v55-plan/out/branch-X.json) and [60 queued cases](../v55-plan/out/ahead-X.json) isolate changes in local state and incomplete groups. These counts describe overlapping diagnostics. They cannot be added to credit.

## Independent observations

The [v54 control](out/independent55-base.json), [source](out/independent55-source.json) and [distribution](out/independent55-distribution.json) each handle 228 cases. The new assortment uses six-cell seed trays, hose by the metre and couplers by the dozen. It varies line count, hidden pitch, linked bore facts, single and grouped requests, exhausted allowance, simultaneous approval and cancellation, pending markers, stock, price, variant, charges, quantity and lost requests.

- Six instances each of 16 corrupt or incomplete receipt conditions differ only in post-read state. In all 96, local lines and product fields are preserved and receipt, history and permission are invalidated. Prefixes, wire actions, step accounting, observed server carts and terminal status stay equal. The remaining 132 records match exactly.
- The fixture counts 18 correct purchases. Six ordinary approvals complete, six artificially injected step markers expire after a view and six orders reach the store before the response is lost. For the latter, only the simulator knows the order succeeded. The client blocks further action on both sides of the simulated charge. Twelve refusals receive no credit in the original fixture, including six with injected cancellation that changes the evidence seen by the client. The other 198 probes stop without a terminal result, many by design.
- An immediate attempt at the injected pending step is blocked. A subsequent read advances the ordinal. The injected marker does not establish a reachable duplicate payment. Track the real contract and warning branches separately. A well-formed response carrying an independent price or quantity change can still update the cache before reconciliation. These are open questions for the next study.

## Repetition and local scope

[Repeated challenges](out/repeat-checks.json), the [isolated request](out/isolated-request.json), [offer runs](out/repeat-offers.json) and [group repetitions](out/repeat-group-3.json) check stability. The isolated request has one observed digest in 50 repetitions per path including the control. Timings use [the original limits](out/timing.json) and two balanced, rotating comparisons of eight approval paths in [series one](out/clock-busy.json) and [series two](out/clock-repeat.json).

All four runs passed. The limit medians were 1.5035 and 3.2179 ms on source and 6.2961 and 1.9261 ms on distribution. In series two, median CPU deltas versus v54 were −0.1080 ms and +0.0595 ms. Measured wall time varied with shared host load. [Rechecking the changed fork_5 peer](out/peer-change.json) moved v55 structural overlap from 0.258112 to 0.257811 and prompt overlap from 0.701313 to 0.701658. Both comparisons stayed inside the local limit.

The first comparison passed against 482 peers. The second comparison and archive are separate steps. These are local results. Keep release on hold following the reported v51 similarity rejection. No paid run, sealed practice, wallet access, registration or submission.
