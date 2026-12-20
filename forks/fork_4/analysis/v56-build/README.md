# fork_4 v56 implementation and freeze evidence

December 20, 2026 · [Confirmed plan](../../update-plan-agent-v56-2026-12-20.md) · [Reproduction](replay.md) · [Verified manifest](out/verified.json) · [First comparison](out/gate.json)

[Source](../../agent.py) at `9a849f5152fe4f4336bdc9944b34b671cbbe7855` implements R from `d5a486acdb1d694615d98928df38db6e85fc72e7` against [v55](../../agent_v55.py) at `9b1bb204b2123e85e2e34b4bcb93ed6fa86e7988`. The distribution and source each contain 899,379 bytes. SHA-256 `dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67` matches the reviewed candidate. Removing 590 bytes leaves 620 bytes under the strict limit.

## Implementation boundary

The only existing function edited is [Runtime.act](../../agent.py#L2157). The four initial checks in the delivery, warning, paid-edit and checkout paths now use [wire_reply](../../agent.py#L2149). It reads the flags with `get` before comparing keys. The deferred offer, delivery edit and detail refresh use [read_reply](../../agent.py#L2153), which checks the key set before indexing. Both require Boolean false flags and an exact integer step. Timing, ownership, prior results, direct replies and order predicates remain with their original callers. No state was added.

The [source](out/expressions-source.json) and [distribution](out/expressions-distribution.json) each ran 7,000 envelopes on each helper. Each accepted 40. False passes, losses and access differences were zero. Expanding the calls recovers the original method text. The [negative controls](../v56-plan/out/equivalence.json) catch changed access order, wrong truth types and changed shape handling. Roll back each helper with its callers if any physical path diverges. A partial candidate must repeat the gates.

## Physical comparisons

- The [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each ran 191 jobs covering 18,328 observations in 146 families, 34 retained checks and 11 controls. All behavioral digests matched R. The [68 earlier panels](out/panels-source.json), 14 additional checks, [570 interruption cases](out/fresh-source.json), [228 retained baskets](out/reserve-source.json), [240 price and quantity controls](out/twins-source.json), [108 payment probes](out/payment-source.json) and [216 warning probes](out/warnings-source.json) also matched. These sets overlap.
- [Integrated observation](out/integrated-source.json) and [direct hydration](out/history-source.json) preserve every compared action, argument, outcome, step count and message count in 703 and 578 runs respectively. They share 540 tasks. The integrated path retains 331 correct orders, 88 correct refusals, 115 missed orders and six unfinished prefixes. Grouping adds 163 and 38 alternate runs. These are local replays.
- [Historical requests](out/receipts-source.json) match 1,146 of 1,254 available requests. Of 74 histories, 65 match to the end. Nine stop when the next model request changes. No later answer is reused past that boundary.

## Independent observations

The new controls ran on v55 and both actual files. Every recorded field other than file identity is equal. The endpoints remain simulated.

- [282 probes](out/independent56-source.json) cover cassettes, braid and buckles with seller attributes, pack sizes, quantities, terms, invented totals, currency, group truncation, replay flag types, errors on both sides of payment and cancellation. The 47 conditions repeat in six configurations. Eighteen orders, twelve false declines and 252 unfinished probes include intentional stops before checkout. A genuine change from 921 to 944 and two false reports of 944 produce the same local price while the latter store still charges 921. A valid envelope cannot prove content.
- [420 shop cases](out/seller-source.json) exercise the public entry point with a 23 CAD clasp, two budgets, three prior receipt sequences, seven last-response formats and ten outcomes. There are 378 initial payments, 314 repeats and 46 exits. All 42 vetoes prevent payment. All 42 lost acknowledgments avoid a repeat. The two explicit stop forms still trigger 34 repeats each among 42 examples each. Only four of 42 mandatory-close cases exit. The mock accepts some forbidden repeats as completed orders. No purchase gain is inferred from those completions.

## Repetition and local scope

[Challenges](out/repeat-checks.json) repeated six times per path, [one earlier variance](out/isolated-request.json) in 50 isolated runs on each of three inputs, [offer checks](out/repeat-offers.json) and [group repetitions](out/repeat-group-3.json) have stable digests. The interrupted distribution worker resumed only missing jobs. Recorded outcomes and thresholds were preserved.

Both series passed the [resource controls](out/timing.json). Median deltas on the limit test were +1.4239 and +1.1683 ms for source, −0.6507 and −0.2517 ms for distribution. All four are below 20 ms. In the first [paired test](out/clock-busy.json), median CPU differences versus v55 were +0.486 and +0.547 ms. In the [repeat](out/clock-repeat.json) they were −0.152 and +0.073 ms, with wall differences of −0.169 and −0.217 ms. The host was shared and these measurements establish no speed improvement.

The first local comparison passed against 484 peers. The [two newly archived peers](out/peer-change.json) match the corresponding distributions at planning time. The reported leading similarities and unpublished maxima are unchanged. The second comparison and immutable archive follow the verified build commit. The user has held release after the reported v51 similarity rejection. No paid run, sealed practice, wallet access, registration or submission.
