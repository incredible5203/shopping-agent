# fork_4 v20 implementation · December 18, 2026

The [v20 decision](../../update-plan-agent-v20-2026-12-18.md) at `4cf22d65cacdade019a9cdbe00322d3af5f92541` selected `ACMFDTXBR`. Source commit `101f59d80e0ed002f14fcc6ea03d02eb022fe9fb` implements that exact candidate. The [frozen v19 control](../../agent_v19.py) at `3e9116aa82dc2f0d79d0e2188871503ddd4a34da` has 874,869 bytes and SHA-256 `4dfeccec1ac20c071d126467583774f31313f812012e6c0519651565387a9ee7`. Both v20 files have 877,672 bytes and SHA-256 `f1470f9a84175316403603d67e6586b72d3f4f495953b70ba30745738c83f3d7`. The increase is 2,803 bytes, leaving 22,327 usable bytes under the strict limit.

## Change boundaries

- [Runtime.act](../../agent.py#L2225) retains an existing pending hold on an equal refresh with verified counts, current permission and the original three-step first-delivery sequence. [The sequence check](../../agent.py#L2262) tracks edit, ask and buy only. It also honors recognized status-only responses without a step when all the original local clocks agree. `checkout_step` is local to this dispatch method. It grants no permission. Roll back the sequence check and dependent refresh together.
- [CartGate.stale_checkout](../../agent.py#L10429) prevents reuse of an approval after a failed order announces a different recognized currency. Preserve the same-unit increase rule, explicit retry invitations, retractions and the separate exit and stock detectors.
- [HrCore.check_duties](../../agent.py#L17406) rejects bounded unsupported promises of free delivery and contradictions in basic color or material before sending. [HrCore.deferred_offer](../../agent.py#L17289) retains standalone free delivery and separate decimal ceilings. Revert decimal parsing and amount confirmations together. Dispatch, spending, consent, ranking and earlier duty checks share the [indexed paths](../v20-plan/out/anatomy20.json) described in the decision.

## New independent cases

The inputs were fixed after selecting the production hash. Each runner compares the v19 control, physical source and physical distribution. Both v20 results must agree on every row. These scripted inputs are now development cases. Costs below use simulated requests only.

| Panel | v19 | v20 | Preserved |
| --- | ---: | ---: | --- |
| [128 displays and carts](out/display20.json), unsupported purchases | 76 | 8 | 40 valid purchases, 128 completions, all eight two-product traces |
| [200 checkout episodes](out/checkout20.json), adverse second payments | 92 | 68 | 60 necessary retries, all 200 completions |
| [32 injected refreshes](out/checkout20.json), adverse second payments | 12 | 4 | Four required renewals, no new attempt after lost consent, cancellation, zero stock or a different total |

[Display coverage](display20.py) uses a wood serving tray in AUD, four and eight tools, tight endings, grey and gray, fractional platform fees and taxes, a fee offset by a discount, a repeated edit and a second product. Sixteen cases reject a misleading message before an edit. In 52 cases a current receipt or total blocks checkout after the cart was edited. This adds 104 scripted requests and saves eight elsewhere, moving 818 to 914. The largest increase is two per case. The simulated increase at 150 microdollars per request is 14,400 microdollars. The eight remaining purchases come from two paraphrases outside the bounded check, each at two budgets and two tool widths. One promises complimentary postage and one misstates the color.

[Payment coverage](checkout20.py) crosses ten response shapes with ten observations and two budgets. In the four covered shapes, inappropriate repeats fall from 32 to eight. All eight remaining cases quote MXN, outside the finite recognized set. The other six shapes retain 60 adverse repeats across a five-tool catalog, late first-delivery markers, a cached question, a numeric marker, a string step and a cached payment. The 32 additional probes stop at a forced attempt. The four remaining refresh failures all involve a cached edit. Identical current edits and two consecutive equal edits are protected. The aggregate 232 checks retain 64 necessary repeats and 2,124 requests. No changed case adds a payment, removes a required retry or alters the first three transmissions. A blocked payment or an exit does not establish that a live evaluator would credit a refusal.

## Preservation and release status

[The shared builder](out/build.json) passed 421 comparisons. The peer inventory grew by one since planning. The worst unpublished structural and prompt similarities remain 0.421107 and 0.775032. Against Hero they are 0.586590 and 0.839653. [Source](out/originality-source.json) and [distribution](out/originality-distribution.json) agree on 111 peer records, 96 distinct hashes, zero unexplained matches and 1,372 reachable definitions of 1,372.

[Verification](out/verified.json) checks 49 comparisons per actual file against the fixed decisions, including the rejected alternatives. [Source](out/source.json) and [distribution](out/distribution.json) retain the nine broad suites with 523 observations, 504/511 graded correct, 211 supported purchases, zero prohibited orders in those suites, 2,367 scripted calls and 27 matching execution traces. The separate [74 historical prefixes](out/history-source.json) retain 65 exact results including 40 credited purchases and four credited declines, with nine pre-existing request boundaries. No trace advances beyond a changed request. On 21 paired cases median CPU and elapsed deltas per case were +0.0874 and +1.3349 ms on source, +0.0635 and +0.8173 ms on distribution. Separate limit medians were +2.3826 and −8.3478 ms, within the 20 ms review threshold.

The first two source runs of the inherited interaction comparison stopped at the v6 versus selected choice digest assertion. All four printed pass counts agreed with the original counts. Those attempts did not save the differing rows. Two further unmodified runs passed with exception reporting enabled. The distribution comparison passed on its first run. Two [isolated rechecks](out/interactions20.json) of v6, v19, v20 source and v20 distribution matched the recorded full-row digests for all 29 choice and 71 supplemental cases. The original source discrepancy remains unexplained. Keep this check on future builds.

The [49 comparisons](physical.py) include [406 prior payment cases](../v20-plan/out/prior.json) with 99 necessary retries, 16 mandatory exits and zero adverse repeats on the selected arm. The [128 forced refreshes](../v20-plan/out/refresh20.json) retain 60 necessary retries with zero adverse repeats in graded cases and 44 ungraded cases. [The independent overlap panel](../v20-plan/out/overlap20.json) still has ten unresolved attempts. Cancellation, availability and preserved billing each have their own acceptance tests.

These are offline measurements. New cases deliberately concentrate on boundary behavior, so the counts do not estimate field frequency. The 72 remaining adverse attempts on the new payment panel and the eight unsupported purchases on the new display panel keep release on hold. Earlier limits on repeated replies, approval scope and multi-item question allocation remain. No new paid or practice evaluation, wallet operation or submission was performed.

## Reproduction

Run in `private/oro`. The plan and control commits are pinned. The retained checks use existing local recordings. The fast verification compares all saved hashes and decision results. Full remeasurement below uses the physical implementation files and an unchanged checkout of the public interface reference. Timings and the peer inventory can change. If the working files have advanced, use the v20 build revision.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v20-build
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
for op in checkout20 display20 interactions20
do
  python3 -IB "$z/$op.py" | cmp - "$z/out/$op.json"
done
for label in source distribution
do
  path=$f/agent.py
  if test "$label" = distribution; then path=$f/dist/agent.py; fi
  python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/retained.py" "$label" static
  for op in panels prefixes matrix interactions decisions limits trace history collect
  do
    python3 -IB "$z/retained.py" "$label" "$op" "$paid"
  done
  for op in prior intersections differences20 stock16 pay overlap20 contact20 provenance20 payextra shop shopextra refresh20 scope20 timing interface reversal paths20 reach20 replay authority payment challenge choices shortages choice16 entry16 catalog19 chain19 receipt19 delivery19 eight19 shop17 groups17 width17 customer17 sequence17 follow17 dialogue inventory endings terms18 notice18 claims18 shipping18 variation answers16 displays16 shopper closing
  do
    python3 -IB "$z/physical.py" "$label" "$op" "$paid"
  done
done
```

[builder.py](builder.py) is the source-to-distribution build step. [freeze.py](freeze.py) invokes the shared version writer after verification and a fresh peer comparison. The writer refuses to overwrite an existing version.
