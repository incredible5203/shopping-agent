# fork_4 v57 implementation and freeze evidence

December 20, 2026 · [Confirmed plan](../../update-plan-agent-v57-2026-12-20.md) · [Reproduction](replay.md) · [Verified manifest](out/verified.json) · [First comparison](out/gate.json)

[Source](../../agent.py) at `918bc1a1b17129bec6ab4d0086d3ab6b9c69bdc1` implements N from `58f6ed8a1f3b24a67baba0de32eae206b6a19777` against [v56](../../agent_v56.py) at `1cda5b06490f5494c75246bdf8cfdc1b9acd5294`. Source and distribution contain 899,892 bytes, up 513, with 107 usable bytes under the strict limit. SHA-256 `e909ab4ddad64d07815e36b8f8a77dd3ced845a6ac191feaa4428d9ce34f191e` matches the reviewed candidate.

## Boundary and rollback

[Runtime.act](../../agent.py#L2361) checks a current single order after two plain replies. The following reply must pass [wire_reply](../../agent.py#L2149) with an integer step equal to the environment, attempt, row and authorization counters. [current_warning](../../agent.py#L10481) additionally requires the supported order and cart, without earlier terms or unknown terms. Only an explicit Boolean pending marker reaches [CartGate.payment_warning](../../agent.py#L10495) in the new mode.

That mode shares the existing whole-message or split status and prohibition rules. It can only set `hold_exit` and returns before any delivery-specific state change, financial classification or closure authority. [The next call](../../agent.py#L2169) checks the hold before dispatch. Direct replies, all-flag delivery, replays, earlier terms, incomplete evidence and other orders retain their earlier branches. Reverting the caller isolates the dormant mode. Revert both edits together to recover v56 byte for byte.

## Physical comparisons

| Overlapping local controls | v56 | v57 | Outcome |
| --- | ---: | ---: | --- |
| [108 payment replies](out/payment-source.json) | 48 repeats | 39 | 9 fewer fourth payments |
| [216 warning replies](out/warnings-source.json) | 202 repeats | 186 | 16 fewer fourth payments |
| [420 seller replies](out/seller-source.json) | 314 repeats | 306 | 8 fewer fourth payments |
| [220 boundary cases](out/limits-source.json) | 220 repeats | 212 | 8 fewer fourth payments, all 32 attempted actions under hold blocked |
| [162 step cases](out/ordinal-source.json) | 102 repeats | 100 | 45 requests with an incorrect step remain |

Each prevented payment in the first four rows removes a simulated completion. The previous mock accepted those prohibited retries. The first three requests and their arguments are preserved. A hold leaves the outcome unresolved. The payment panel retains 24 incorrect step attempts including 12 fixture errors. Those pre-existing failures remain visible in the records.

The [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each ran 191 jobs covering 18,328 observations in 146 families, 34 inherited comparisons and 11 controls. All behavioral digests matched N. The [68 earlier panels](out/panels-source.json), 14 additional checks, [570 interruption cases](out/fresh-source.json), [228 reserve cases](out/reserve-source.json), [282 earlier baskets](out/baskets-source.json) and [240 paired views](out/twins-source.json) agree with the reviewed results.

[Integrated observation](out/integrated-source.json) and [direct hydration](out/history-source.json) preserve every compared action, argument, outcome, step count and message count in 703 and 578 runs respectively. They share 540 original tasks. The integrated path retains 331 correct orders, 88 correct refusals, 115 missed orders and six unfinished prefixes. Grouping adds 163 and 38 alternate runs. [Historical prefixes](out/receipts-source.json) match 1,146 of 1,254 requests. Of 74 histories, 65 match to completion. The other nine stop when the next model request changes. No later answer is reused.

## Independent observations

The new controls ran on v56 and both actual files with simulated shops.

- [260 shop cases](out/independent57-source.json) cross two different product, currency and role sets with two budgets, five reply shapes and thirteen responses. Only the eight current uppercase and split prohibitions change. Retries fall from 188 to 180, completions from 232 to 224, exits stay at 24. No additional call or new message. Cancellation and missing replies never lead to another payment. German prohibitions, a seven-cent fee, expired approval, exceptions and nested terms still expose retries.
- [282 basket cases](out/bundle-source.json) vary cutting guides, cutters and steel, units, prices, sellers, stock, approvals and receipts. All fields match v56 apart from identity. Repeated coherent false receipts still resemble valid changes.
- [36 shared-role cases](out/dual-source.json) retain 24 completions, 12 orders and zero unsafe orders. Conflicting responses never authorize a purchase.

## Resources and comparison scope

[Challenges](out/repeat-checks.json) repeated six times per path, [one earlier variance](out/isolated-request.json) in 50 isolated runs on each of three inputs, [offer checks](out/repeat-offers.json) and [group repetitions](out/repeat-group-3.json) have stable digests.

[Interleaved timing](out/timing.json) on the 21-case checkout comparison against v56 shows CPU median differences of +0.231 and +0.226 ms for source, +0.015 and +0.109 ms for distribution. Elapsed medians range from −1.884 to +4.373 ms. The separate limit check ranges from +0.485 to +2.771 ms. The 20 ms review threshold was not reached. [Paired checkout](out/clock-busy.json) and [repeat](out/clock-repeat.json) preserve all outcome digests. CPU medians differ by at most 0.282 ms across these runs. Shared host load makes elapsed differences unsuitable as a speed claim.

The first standard comparison passed against 484 peers. The [separate peer comparison](out/peer-change.json) records the two changed distributions by content, with both v56 and v57 below the local ceiling. The highest unpublished structural and prompt similarities are 0.397863 and 0.741399 in the first gate. The second comparison and immutable archive follow the verified build commit. Local comparisons cannot predict service acceptance. Release remains on hold after the reported v51 similarity rejection. No paid run, sealed practice, wallet access, registration or submission.
