# Fork 2 v29 development build

December 17, 2026 · [Frozen v28](freeze-agent-v28-Codex-2026-12-17.md) · [Plan and review](update-review-agent-v29-Codex-2026-12-17.md) · [Reproduction](analysis/v29-build/README.md) · [Audit](analysis/v29-build/audit-Codex.json)

**Built for further evaluation. Release remains blocked.** The [working file](agent.py) and [distribution](dist/agent.py) are identical at 895,921 bytes, SHA-256 `d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014`. The increase from frozen v28 is 2,320 bytes. Another 4,078 fit below 900,000. The [builder](analysis/v29-build/build-Codex.json) passed its size, entry point, security, identity, explanatory text and local similarity checks. These checks cover local packaging only. No freeze, submission or paid call was made.

## What changed

1. [Interview.note_reply](agent.py#L8643) records a separate stop on cart changes. It requires a recognized, successfully delivered cancellation in a short checkout or instructions exchange, a matching plain buy or order request and one unit of one named product. Simple assent or a preference cannot grant a new edit. Certain explicit requests to prepare that item in the cart without paying can lift the edit stop, including after a supported intervening reply. The existing `cancelled_order` stays in force for [payment refusal](agent.py#L10901).
2. [Runtime.act](agent.py#L2305) checks the new stop at the existing cart dispatch boundary. It retains the old shopping stop and the exception for a refusal on a shared tool. This covers proposals made during the conversation and at termination. Clearing the new flag cannot clear the original shopping restriction or payment refusal.
3. [Ending.refresh_checkout](agent.py#L14419) returns before preparing a refresh when at most one action remains and there is no process requirement or the message allowance has been spent. Review, customer contact, product selection and the final decision keep their earlier rules. In [399 independent cases](analysis/v29-build/independent-Codex.md) the guard avoided 118 of 341 preparations and kept 41 still-needed boundary checks. It saved no store or model calls in isolation. Returning one action earlier lost ten purchases in a deliberately faulty variant.

The [structural check](analysis/v29-build/independent-Codex.json) found exactly those three changed compiled units and 2,086 unchanged. Product substitution, price conditions, payment permission, read scheduling, prompt text and layout experiments remain outside this build.

## Why the implementation differs from the plan

The former proposal assigned a general shopping stop. In [64 new paths](analysis/v29-build/cancel-results-Codex.md) it lost 12 v28 successes, including literal text and legitimate cart-only restarts. A requested caption can contain the words “Cancel my order.” Requiring an order context alone still lost four successes. Allowing a restart alone lost eight. The [combined approach](analysis/v29-build/cancel-ablation-Codex.json) separates permission to edit from permission to pay.

The first combined version lost eight [delayed restart paths](analysis/v29-build/cancel-delay-prior-Codex.json). After addressing those, a [two-product test](analysis/v29-build/cancel-pair-prior-Codex.json) exposed four lost preparations because cancellation covered multiple products while reinstatement handled only one. Restricting the new stop to one unit of one product preserves the prior behavior on both sides of this boundary. Multi-item cancellations remain open. The [source manifest](analysis/v29-build/sources-Codex.json) preserves these rejected inputs for repeat testing.

## Results and limitations

| Offline test | Frozen v28 | Selected v29 |
|---|---:|---:|
| [Cancellation, restarts, delayed replies and two-item controls](analysis/v29-build/cancel-results-Codex.md) | 42/116 | 88/116 |
| [Independent and additional challenge sets](analysis/v29-build/compare-Codex.json) | 40/86 and 24/78 | 42/86 and 42/78 |
| [One proposal and repeated proposals through the full entry point](analysis/v29-build/loops-Codex.json) | 12/48 and 24/48 | 18/48 and 36/48 |
| [Targeted safety controls](analysis/v29-build/endpoints-Codex.json) | 112/112 | 112/112 |
| [Reserve comparison](analysis/v29-build/reserve-Codex.json) | 50 purchases in 192 cases | Same 50 and identical checked outcomes |

Treat each suite separately. Some cases overlap. The single-proposal script completed no positive purchases in either version. Repeated proposals preserved all 24 valid purchases, with store actions down from 384 to 288 and simulated model calls from 684 to 558. The [49-group comparison](analysis/v29-build/matrix-Codex.json) matched the earlier review on 4,156 paths, with four gains, no lost or changed successes, no additional contacts and no measured increases. In the two challenge sets only the internal shopping mandate differed from the old proposal on 24 rows. The new flag enforces the edit stop separately.

The [standard gates](analysis/v29-build/gates-Codex.json) passed 49 current checks, 67 duties, 56 holds, 672 recovery cases with 156 orders, transport and local corpus checks. Five historical suites still have incomplete baselines. All [792 paired basket comparisons](analysis/v29-build/paired-Codex.json) matched. The [archive replay](analysis/v29-build/replay-Codex.json) retained 288 complete histories out of 296, including 201 prior successes. Two v25 and six v24 histories stop at their previous divergence. No outcome is assigned beyond it. These figures cannot establish a live score gain.

**Unresolved safety issues.** The focused suite still has 28 misses. A cart-only request followed by “No changes” led to a simulated charge of 1,100 US cents on both terminal routes. Other misses include six two-product cart writes after cancellation, twelve unsupported cancellation paths, four refusals where literal text was mistaken for a cancellation and four cases involving color or a renewed edit restriction. The new rule does not validate the proposed product variant after a restart. Price-bearing questions, arbitrary conversation, changed targets and monetary conditions need separate work before release.

The [per-path comparison](analysis/v29-build/compare-Codex.json) distinguishes fewer prohibited edits from safer checkout. Prohibited edits fell from 28 to 26 in the 86-path set and from 42 to 24 in the 78-path set. The respective counts flagged unsafe remained 42 and 36. No newly unsafe, invalid or prohibited path appeared in the comparison. The reduction in edits establishes no reduction in unauthorized payments.

**Rollback.** Restore the original cart predicate and reply block together to revert cancellation handling. The resulting source must match the `reserve` digest in the manifest. Remove the refresh return separately to restore v28. Rebuild and recheck both files after any rollback.
