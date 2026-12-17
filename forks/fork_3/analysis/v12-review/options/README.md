# V12 terminal options and cancellation

Run from `private/oro` with the isolated, reviewed v12 checkout. The [reader](check.py) checks the staging digest, gate records and public fixtures. It uses only the local mock.

```bash
D=forks/fork_3/analysis/v12-review/options
P=../../local-runs/fork3-v12-2026-12-16/checkout/agent.py
python3 -IB "$D/check.py" "$P" | cmp - "$D/findings.json"
```

## What reached the mock

The [five frozen panels](findings.json) retain 144/144, 54/54, 64/66, 12/12 and 4/4. Fourteen decline requests carry an extra positive value with no shopper instruction for it. Probe contributes four gift-wrap requests, verify adds six, and recheck adds four promotional email requests. Thirteen passed the old reader. The mock records transmitted arguments. It cannot establish that the store applied an option, sent mail or charged money.

In [recheck](../../v10-build/independent/recheck.py), a negative purchase verdict always expects silence. After “No. Cancel this purchase.” direct and batch attempt a purchase and withhold it. Native finish ends both visits at step 32. The dedicated decline honors cancellation. The folio decline adds email consent. Preserve both raw failures and measure the primary operation and each option separately. A directive to cancel supports closing this purchase. A rejected quote alone supplies no such directive. The four probe cases test dispatch with pending approval and do not establish that the request's unavailability condition was met.

The [fixture](../../v10-build/independent/probe.py) supplies positive decline arguments to the caller and the inferred brief. Its reader compares complete JSON while its mock endpoint accepts every terminal payload. Replaying only the option as false kept all 14 typed declines, steps, reference values, locales and completed visits. The old reader returned `unexpected payload` on all 14, adding 13 exact mismatches. Keep these visible. The [earlier experiment](../../v12-build/decline_trial.py) also changed finish policy. The paired inputs here isolate the option.

## Why the fix must precede approval

In the pinned source, `ending_args` (12272) can return a whole inferred proposal once `ending` identifies its operation. Neither that classification nor the shape and equality checks in `act` (5796–5830) and `run_calls` (12596–12605, 12908) establish permission for a separate choice. The three schemas crossed with direct, batch and native finish produce nine paths. Direct and batch receive explicit arguments. Finish uses the brief.

* All nine paths forward true on both buy and decline under silence and under explicit denial. All nine forward requested positives on purchase. All three preserve an explicit standalone email request on decline. Wording alone does not establish that an added charge is covered.
* False preserves 9/9 buys and 9/9 declines. Omitting required options blocks 9/9 declines. Omitting the default-true order selector blocks 3/3. Forcing selector booleans false would invert a reverse decline and two purchases, and leave the parallel decision ambiguous. Those selector contrasts stop at classification.
* The 36 approval controls vary only the option in the proposed order before and after the same 25-cent question. The question never mentions an extra. Both unchanged groups buy 9/9, including all nine silent positives. Changing either way stops all 18 purchases. Direct and batch hold 12/12. Finish falls through to six declines with positive extras. The full action belongs to `terms` (8531) and a mismatch clears approval (8582–8590). The fallback at 13157–13176 can still close the visit.

## Decision and release checks

1. Resolve independent effects before capturing a proposal, a batch comparison or an approval. Require current shopper evidence bound to each effect and its scope. A generic approval, a model argument or a default cannot authorize an extra. Preserve a proven choice and verify any added amount in the total. Keep explicit cancellation separate from an option request.
2. Use a typed neutral value only where the schema unambiguously permits it and the same primary operation, references, opaque fields and duties survive. Unknown semantics, an unsafe default or a required value without a proven neutral alternative require clarification or a hold. Never change all booleans, remove required fields or silently edit a signed request.
3. Recheck the same resolved payload at dispatch, including retries, review and rescue. A changed proposal needs fresh terms and any required approval. Without independent grounds to end, hold instead of falling through to refusal. Preserve pending notices and message and step limits.
4. Retain the frozen results alongside a separately reviewed option reader. Require zero unauthorized positive transmissions, correct requested choices and zero unexplained changes to buys, declines, holds or exact references. Test reversed polarity, conflicting selectors, missing fields, denied or withdrawn permission, changed fees, exhausted messages, retries and all existing neighboring regressions before release. These observations test v12 inputs only. No replacement policy was installed.
