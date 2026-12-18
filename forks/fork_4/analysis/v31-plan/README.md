# Evidence for the fork_4 v31 plan

[Decision and rollback rules](../../update-plan-agent-v31-2026-12-18.md) · [Frozen control](../../agent_v30.json) · [Edits](trials.json) · [Reproduction commands](replay.md) · [Row audit](out/verified.json)

The frozen, working and distributed v30 SHA-256 is `9a160c3897a793555493cebc445c255a5e7ad3d7a43b5f45ce1576e098c5fbe9`. All experiments use disposable copies. `ILFJG` is a planning choice with SHA-256 `8032fe3571439b0e785fc479cfbe38f7bfc7533a1fbf9ba2c8acc08469b752ea`. No working source has been replaced by this trial. No new paid score, qualification, registration or submission.

## How to inspect an observation

* The 21 `test-`, eight `independent-` and six `fresh-` groups are now development cases. Control digests must match [v30 planning measurements](../v30-plan/out/verified.json) or [the physical v30 observations](../v30-build/out/verified.json). The six `new-` groups add 966 observations. They cover separate limits, wording, fake steps, option changes, bad rechecks and vetoes. They reuse store utilities. These cases are no longer held out.
* In each family, start with `base.rows`. Overwrite just the named keys from the applicable `changes` object to recover that trial. `before` provides the previous values and `digest` covers the entire sorted result. Look for the selected comparison in the corresponding `chosen-` file. [Preference history](out/new-history.json) contains all trials together. Check the [240 original purchase branches](out/fresh-purchase.json) alongside the [selected branches](out/chosen-fresh-purchase.json), for example. Some stores capture only the actions after a fixed prefix. The loader asserts the prefix and message limits. Grade, wire transmission, number of requests, number of shopper contacts and completion are distinct.
* [The historical family file](out/families.json) stores 50 paired controls and 34 inherited observations. Each paired entry has `screening` and `selected` records. Unchanged observations can be inspected with the original driver and their required digest. [The duty exception](out/matrix-physical-duties.json) keeps the detailed step-by-step comparisons. The 35th historical driver is the [separate closure and reserve comparison](out/chosen-diagnosis-payment15.json). [The reader trace](out/chosen-diagnosis-trace.json) compares directly to v30. [The older prefix difference](out/chosen-audit-prefix.json) is retained.
* A strict assertion is a failed comparison. [Screening failures](out/rejections.json) and the `rejection` entries in settlement and contract panels keep those failures. When the old checkout test cannot proceed, [the exit](out/diagnose-pay.json), [settlement](out/diagnose-fresh-settlement.json) and [contract](out/diagnose-contracts.json) diagnostics capture actual locals at the original assertion. A missing payment can invalidate that test's preconditions. Never count the changed prefix as a completed retry.
* [Step and option probes](out/new-clock.json) record four boolean-step attempts rejected by the simulated store at an already used step. Those records retain failed arguments, have no completed order and remain separate from grading. A customer cancellation can also stop the history fixture before its intended edit. Such a row must have a real stop and no order.
* [The index](out/chosen-audit-index.json) covers all three changed methods, callers and state access. [Static checks](out/chosen-check-static.json), [shared gate](out/chosen-scan.json), [interleaved timing](out/chosen-audit-timing.json), [limits](out/chosen-check-limits.json) and [scripted costs](out/chosen-audit-cost.json) are separate measurements.

## Trial labels

| Labels | Comparison |
| --- | --- |
| S, T, K | Enforce replay alone, step plus cart, or both on the broad direct path. Check checkout assumptions separately. |
| A, C, I | After a previous contact use the log length, the requested step, then the requested step without an end-stage obligation. [A](out/cycles-A.json) loses four seeded successes. [C](out/cycles-C.json) restores them but still loses two dual-duty completions. [I](out/cycles-I.json) keeps both controls. |
| L, W, Z | Anchored delay instructions, a broad keyword veto, or removal of the end-duty exception. Only L qualifies. |
| F, E | Acetate only, or acetate and an alias. Keep the alias contrast uncredited. |
| H, J | Retain a previous deferred requirement on a lost or empty second answer, then extend to null, whitespace and explicitly truncated replies. |
| G, R | Veto an observed same-category conflict, or require the named row unconditionally. R loses a valid order. |
| Q, P | Freeze after an exit prohibition or a captured status. Both lose completions. |
| O, B, D | Fallback assignment, unconditional order question, or numeric claim check with an added question. The [owner](out/independent-owner.json) and [claim](out/independent-quotes.json) controls reject them. |
| ALFHG, CLFHG, ILFJG | First combination, starting-step correction, final bounded trial. The order of letters specifies exact replacement order in [the trial table](trials.json). Each string is interpreted only within this plan. |

## Acceptance and limits

The [verifier](out/verified.json) checks the selected hash against normalized row digests and retains task keys for incremental calls, corrected flags and outstanding historical flags. No new unsupported transmission, unverified order, lost valid outcome or lost completion is accepted. Earlier contacts and scripted calls are compared separately, including extra calls to stop after invalid permission. Synthetic cost increases on the calibrated hold subset are intentional. The trial leaves first-grant, end-duty and settlement blockers. Preserve those failures in the next physical build and add genuinely new controls before any release decision.
