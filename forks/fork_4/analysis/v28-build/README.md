# fork_4 v28 build and verification · December 18, 2026

[Plan](../../update-plan-agent-v28-2026-12-18.md) · [Selected comparison](../v28-plan/out/verified.json) · [Build gate](out/build.json) · [Physical checks](out/verified.json)

## Scope and identity

Source revision `fabaf2d43bc8c39bb4d4bc7c0717f4cff4da8192` implements `VXFR` selected in `fb6ac0a29c48b2edc7fefacf6587466d9ecdfb64`. The [source](../../agent.py) and [distribution](../../dist/agent.py) match the selected bytes exactly. SHA-256 is `4ad23332e2882977f048467f2f6f5b75f54173dd58881958015eb34a72beacdc` at 898,942 bytes. This adds 1,193 bytes over [v27](../../agent_v27.json) and leaves 1,057 usable bytes below the exclusive 900,000-byte limit.

* [CartGate.message_evidence](../../agent.py#L10726) recognizes additional explicit withdrawals and holds in another buyer field. It denies the current order key. The pending ending and rewritten confirmation exclusions stay in place.
* [Runtime.act](../../agent.py#L2308) carries an explicit mandatory payment exit across identical edits using the existing pending cart record. It requires the original three-step order, current consent, exact receipt and Boolean replay marker with the corresponding sequence proof. Ordinary discontinuation and capture remain outside the extension.
* [The fabric check](../../agent.py#L2451) includes Bamboo. An affirmative to two recognized offers that both exclude the listed fabric cannot authorize it in the one-contact interview.
* [_EnvLane.keep_group](../../agent.py#L1738) records the exact extra steps in the first accepted, ordered, homogeneous read group. [The product answer reader](../../agent.py#L2440) uses this evidence only after every observation is consumed. The shared clock, stock proof, rewritten confirmation and payment clock remain unchanged.

[The dependency index](../v28-plan/out/final-anatomy.json) shows three changed methods, 1,221 unchanged indexed members and one new field, `read_extra`. There is no new prompt, model, tool, inventory policy, ranking formula, cart mutation or budget. The [shared build gate](out/build.json) passed 435 comparisons. The largest structural and prompt Jaccard against unpublished peers were 0.413168 and 0.764590. The [source](out/static-source.json) and [distribution](out/static-distribution.json) checks each covered 125 comparisons over 109 distinct hashes with zero unexplained matches. All 1,378 functions have a static path.

## Fresh store cases

[The driver](independent.py) exercises the archived v27, isolated changes and both real files. A separate [checkout driver](checkout.py) crosses approval with payment. Cases are scripted locally. The counts measure different outcomes and must stay separate. A prevented request receives no inferred score.

| Family | Cases | Supported orders or retries v27 → v28 | Adverse orders or repeats v27 → v28 | Scripted calls v27 → v28 |
| --- | ---: | ---: | ---: | ---: |
| [Approval](out/new-approval.json) | 60 | 4 → 4 | 12 → 4 | 492 → 516 |
| [Payment](out/new-payment.json) | 210 | 78 → 78 | 52 → 30 | 1,638 → 1,638 |
| [Fabric](out/new-fabric.json) | 108 | 26 → 26 | 11 → 2 | 642 → 642 |
| [Product and later approval](out/new-joint.json) | 126 | 7 → 7 | 26 → 8 in 72 graded cases | 143 → 125 |

1. The eight changed approvals cover a weekday wait and putting the order on hold. Each retains the preceding cart and question, sets the denial and replaces checkout with a completed refusal. Each uses three more scripted requests. [The planned denial control](../v28-plan/out/final-denial.json) independently establishes the ordinary denial cost. All 60 cases finish. The remaining four wrong purchases follow “Actually, hold this order until I reply.” References to marketing, invoice delivery and an old answer are preserved.
2. The 210 settlement cases include 42 complete episodes and 168 forced continuations after edits. Six repeats become completed exits. Sixteen disappear after an identical or replayed edit. All 78 permitted retries remain. Of 30 risky repeats, 18 involve a pending transaction outside the exact exit wording. Twelve involve a late or numeric replay marker. A transmission alone cannot establish duplicate billing.
3. All 108 fabric cases finish. Nine wrong purchases stop before the cart edit. The material actually listed is hemp. The two remaining wrong purchases follow assent to an unrecognized flax-or-rayon offer. Pairs including the listed fabric remain separate scope controls.
4. The 126 product and approval cases use a new store with four pencil cases, a hidden closure preference and a later approval duty. They end at the attempted purchase or the first mismatched prefix. One three-read group is compared with single calls, two groups, reordered results, a mismatched ID, a replay marker and a dropped result. Among 72 graded cases, wrong attempts fall from 26 to eight. The 36 separate scope probes include ten prior and eight remaining product errors. The 18 dropped-result cases stop at the prefix. Across all rows the count of product or authority conflicts falls from 36 to 16. V alone leaves 20, R alone leaves 30 and VR reproduces both real files. Reordered, mismatched, replayed and multiple groups each account for four residual conflicts. An eligible cart after a valid group can still be held at the separate confirmation clock.
5. [Another 48 cases](out/checkout.json) couple the actual approval writer to payment with ordinary and replayed receipts, a direct follow-up and a forced identical edit. A plain refusal and the Wednesday hold now lead to identical completed exits. Twelve unauthorized first payments and eleven repeats after required exit fall to zero, with four cases in both groups. V alone leaves seven repeats. X alone leaves twelve unauthorized first payments. All eight supported retry or status requests on the direct affirmative remain. The coupon-only restriction retains its first payment and all authorized follow-ups. The model call count falls from 408 to 384. Six forced continuations never start after a completed refusal, increasing the number of completed episodes from 30 to 36. This is a boundary effect in the harness.

## Retention and remaining limitations

[Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each reproduce 113 comparisons. These include the [85-job matrix](../v28-plan/out/final-panels85.json), 25 additional checks and all three [contract](../v28-plan/out/contract-opening.json) placements. [The runner](physical.py) uses the physical path for the selected arm, records its use and requires the complete result digest. The group test initially imported the older build helper instead of the simulated shop because its dispatch depended on the first command-line argument. Restoring the original argument position fixed that test. Both physical group runs were repeated. The build summary and 85-job matrix have separate file names.

* [The strict cases](out/panels-source.json) retain 504/511 graded decisions across 523 observations, 211 supported purchases, zero prohibited orders in this panel and 2,367 scripted requests. [The 37 variants](out/matrix-source.json), [four interaction variants](out/interactions-source.json), [decision checks](out/decisions-source.json) and [27 traces](out/trace-source.json) match the plan. [The older recordings](out/history-source.json) match 65 of 74 exactly, including all 44 credited episodes. Nine stop at the model boundary.
* The [old prefix assertion](../v28-plan/out/final-prefix.json) still rejects two of 15 keys. Preserve the [audited differences](../v28-plan/README.md) including the four completed refusals, two blocked attempts without completion credit, two reason changes and the exact payment, reserve and scope deltas. Only 29 of 35 inherited drivers are exact matches against their original references. Three differences predate this change. Three are independently checked in this version. No older fixture was edited.
* [The 540-task controlled replay](../v28-plan/out/final-accepted.json) retains all 283 previously supported submissions. With the injected accepted read group, the five former mismatching submissions stop. This gives no measured paid gain. In the [54-case transport panel](../v28-plan/out/final-groups.json), four prevented wrong orders become false declines. The [paid v26 evidence](../v26-eval/README.md) remains the reference. The 89 mismatching and 44 empty carts require separate recovery work.
* The common timing medians are −0.7318 ms per case on [source](out/limits-source.json) and +1.8404 ms on [distribution](out/limits-distribution.json). On eight paired 21-case rounds against v27, CPU and elapsed medians are +0.2292 and +0.2428 ms for [source](out/timing-source.json), +0.2158 and +0.0552 ms for [distribution](out/timing-distribution.json). All are within the 20 ms review threshold.

**Release remains on hold.** Conflicting instructions with an ending duty, unverified confirmations, pending settlement, reversals on exit, unrecognized fabric choices and repeated or malformed groups still need independent resolution. [The ending cases](../v28-plan/out/final-new-end.json) retain 54 conflicting purchases. [The 252-case payment panel](../v28-plan/out/final-build-payments.json) retains 20 risky repeat attempts, including 14 nonstandard string steps. Overlapping test populations cannot be added. No automatic replacement, forced purchase, paid evaluation, submission or live practice was performed.

## Reproduction

Use the private repository at this build commit. The saved report can be checked without running a store. Full regeneration in a disposable checkout needs the older local recordings and matching peer inventory. Timing and peer counts can change. Run the [freeze writer](freeze.py) only once on the verified, committed build. The common builder rechecks changed peer inputs when fingerprints have been preloaded.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v28-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
mkdir -p /tmp/oro-f4-v1/v28-build
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/builder.py"
python3 -IB "$z/measure.py" "$recordings" 7
for label in source distribution
do
  file="$f/agent.py"
  if [ "$label" = distribution ]; then file="$f/dist/agent.py"; fi
  python3 -IB "$f/analysis/v1-build/originality.py" "$file" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/retained.py" "$label" static
  for op in panels matrix interactions decisions limits trace history
  do
    python3 -IB "$z/retained.py" "$label" "$op" "$recordings"
  done
  python3 -IB "$z/physical.py" "$label" timing "$recordings" > "$z/out/timing-$label.json"
done
for op in approval payment fabric joint
do
  python3 -IB "$z/independent.py" "$op" > "$z/out/new-$op.json"
done
python3 -IB "$z/checkout.py" > "$z/out/checkout.json"
python3 -IB "$z/verify.py"
```
