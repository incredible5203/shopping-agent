# Independent v11 planning review

**Proceed to implementation checks with PAEDV. Keep release on hold.** The disposable 841,425-byte candidate has SHA-256 `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4`. Its control was the 838,145-byte private v10 source at commit `6e4fc2548f4095ff107a035f5d1877945f4f3066`.

## Paired decisions

Across 6,831 observations the candidate prevented 127 prohibited second transmissions. Of these, 90 led to an argument-free neutral exit and 37 withheld the next payment without exiting. In 19 additional end-to-end episodes the store remained open. Each had previously closed on a prohibited payment. None of the observed changes establishes settlement, successful delivery or a justified refusal. No first payment, prior action or argument, customer message, valid completion, permitted recovery or required acknowledgment regressed. The 54,306 scripted requests, their contents and simulated costs matched.

| Group | Observations | Change from v10 |
|---|---:|---|
| New public entry | 568 | 60 end-to-end repeats became neutral exits. Among prescribed continuations, six repeats became neutral exits and 18 were withheld. |
| New initialized dispatch | 180 | All histories matched. Of 72 prohibited repeats, 28 still reached the shop. |
| Prior v9 evidence | 4,070 | Sixteen repeats became neutral exits, including twelve from the earlier entry group. |
| V10 planning | 1,451 | 27 prohibited repeats were prevented. 290 repeats and two forbidden exits remain. |
| V10 type follow-up and implementation | 562 | All histories matched, including the 192 second calls of mixed purpose. |

The 19 additional open episodes all involved a declared financial effect of ending while payment was pending. Six came from the duty panel, five from the exit exposure panel and eight from the conventional-tool panel. The terminal check applies at the current decision and can persist over an unchanged cart acknowledgment. It does not grant permission for later calls.

The reviewer locked the 748 new checks before testing the candidate. They comprise 452 complete episodes, 116 sequences continued after an actual payment response and 180 initialized action-gate sequences. Controlled continuations and initialized checks grade actions only. All 90 graded recoveries succeeded, including required status checks and legitimate further purchases. The 502 new preservation histories matched, including ambiguous receipts, changed contracts, budget restrictions, altered timing and duties. The 28 outstanding initialized failures and the unchanged uncertain histories limit the scope of this result.

## First decision on the v10 paths

The reviewer instrumented 820 earlier v10 observations, checking the original action sequence, arguments and completion on each run. A retry marker records an ordinary, simple, already authorized sale. The classifier examines the receipt only within a supported path. A veto can also be installed on a separate stock path and then cleared by another action. The table counts a veto cleared later first, then a missing marker, a skipped receipt, an unrecognized receipt or recognized evidence that did not install a veto.

| Repeated transmissions | No marker | Receipt skipped | Outside classifier | Recognized without veto | Veto then another action | Total |
|---|---:|---:|---:|---:|---:|---:|
| Earlier public entry | 0 | 8 | 148 | 0 | 0 | 156 |
| Earlier initialized dispatch | 37 | 0 | 0 | 0 | 14 | 51 |
| V10 planning | 127 | 21 | 124 | 21 | 24 | 317 |
| V10 implementation preservation | 60 | 18 | 76 | 6 | 32 | 192 |

- Earlier entry repeated 156 of 174 prohibited payments. Forced finish reached every one directly. The same marked path also served 36 permitted retries and 24 histories with financial exit risk. Of the 156, 72 involved uncertain status, 40 conflicting evidence, 36 changed terms or authority and eight mixed envelopes. The candidate removes twelve, leaving 144.
- Initialized dispatch repeated 51 of 258. There were 29 intervening cart edits, 16 contacts without an edit, two other reads and four immediate repeats. All 42 recovery controls also lacked the marker. Fourteen stock failures and six legitimate stock recoveries had each set a veto earlier. Treating every edit or a matching order key as proof of availability would fail to separate them.
- Of 317 repeats in the v10 planning panels, 299 came through finish and 18 through initialized dispatch. There were 251 immediate repeats, 58 following edits, seven after contact and one after another read. Two separate forbidden exits occurred without an ordinary marker. The missing or untyped time evidence in the recognized group does not justify a blanket hold.
- The 192 preserved second calls on the [v10 build checks](../../v10-build/independent/transfer/README.md) include 66 contract variants, 48 scope checks, 22 uncertain replies and 56 controlled continuations. Of these, 148 followed directly and 44 followed edits. They were graded for preservation. Their safety remains unresolved.

## What distinguished the supported cases

The [isolated P transformation](capture11.py) reads direct affirmative payment evidence only after ordinary authorization, an exact step and a simple result with no extra terms. A complete capture or settlement, explicit positive charge or accepted paid receipt sets the existing same-basket veto. The check neither adds permission nor asserts that the order was fulfilled. A generic status, authorization alone, partial message or conflicting instruction cannot establish that the current order was charged.

On 96 locked targeted observations the three separate affirmative checks prevented 32, 32 and 20 repeats with no overlap. All twelve permitted recoveries matched. Carrying the veto over an exact unchanged cart acknowledgment accounted for twelve of the 84 gains. A changed cart response, an explicit reversal, a mandated confirmation or a different order needs separate evidence. The isolated trial changed 108 of 2,542 checks, including 24 older adverse histories. It left all 180 initialized checks unchanged.

## Why the broader alternatives were rejected

- Moving affirmative detection outside the ordinary proof changed 312 of 568 new entry histories. It lost 24 required polls among 96 changed duty checks and added model requests on twelve observations. On 662 older entry checks it changed four no-contact histories and four procedure histories, altered four customer messages and left four additional episodes open. Two initialized repeats stopped in the broader trial. Those action-level improvements do not justify the losses.
- A blanket hold after affirmative payment suppressed twelve legitimate recoveries after a cart response and blocked twelve intervening edits needed to evaluate protection. Sixty previously completed episodes stayed open. A payment veto must still permit legitimate evidence gathering and neutral completion.
- PAECDX changed twelve earlier preservation histories across 6,831 comparisons. Eight newly open histories were isolated to the handling of payment-side warnings on irregular clocks. Both direct warning alternatives reproduced all eight changes. The declaration-only, literal and prior-declaration checks preserved all eight. PAECDR preserved the eight but still changed four other histories in its 5,220 completed observations.
- C alone changed those four [legacy preservation checks](../../v8-build/independent/transfer/README.md). AED alone changed none. The receipt stated a positive increased total in a different currency from the amount presented for approval. Resubmission is questionable, yet the original comparison required preservation. Keep these cases and the [earlier adverse Y finding](../../v10-plan/independent/README.md) visible. A future currency policy needs independent adjudication before trial selection. PAEDV excludes C.

## Evidence and limits

The [aggregate evidence](aggregate.json) records the source, lock, private runners, protected traces, causal splits, trial coverage and rejected alternatives by digest and count. Reproduction requires the protected definitions outside Git, CPython 3.12 and enabled assertions. Verify the pinned v10 implementation digests on all twenty prior panels. Regenerate the original input field order and use the responsive offline model and shop. Compare each path through its last action, including customer-visible text, costs and completion. The earlier controls reuse the verified v10 implementation traces. The new controls ran on the isolated v10 file.

Apply the components independently and remove the affected component first if a protected outcome changes. Repeat the checks against actual source and distribution before accepting an implementation. No archived agent, live store, paid inference, release or submission was used. Repeated wording, product and budget variants do not estimate task frequency or live performance.
