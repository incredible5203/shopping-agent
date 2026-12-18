# fork_4 v21 implementation · December 18, 2026

The [v21 decision](../../update-plan-agent-v21-2026-12-18.md) at `f2400a6a51ec8534280805f97db1cf4b56495c66` selected `ERNSJWC`. The control is the [v20 archive](../../agent_v20.py) at `938270a812f3e74bd5aa5c9aa2fb7872fe04d633`. Commit `5d3e938fdac5a718abd2dff025a963fc05cd1e3c` reproduced the 882,228-byte selected trial exactly. Independent tests then exposed a lost-success case. The [revised source](revision21.py) at `6e4aa635110b53feb50acedbab61bcee4bb19d3e` is 882,395 bytes, up 4,723 from v20. It has SHA-256 `db526809967f7212d7bf2071e10def74b3090a9e71097b0ab359e44fcea9432a` and room for 17,604 more bytes below the strict 900,000-byte limit.

## Production behavior

- [Runtime.act](../../agent.py#L2399) records attributable buyer replies and direct product evidence. [CartLines.field_terms and field_answer](../../agent.py#L11157) require an unambiguous quoted category, an explicit field and an exact value or a corresponding buyer reply. Optional language, unsupported replies and ambiguous categories do not grant new authority.
- [field_details and field_conflict](../../agent.py#L11191) bind the literal field to the product ID and category, with whitespace trimming and case folding of values. Direct open, offer and comparison results can supply evidence. Opening lists and search summaries alone cannot. A later category-free record can update an already bound ID only when the exact field is supplied. Null means missing. An unrelated sparse record leaves the evidence intact. Replayed and explicitly truncated reads cannot replace it.
- [Candidate filtering](../../agent.py#L15343), [stated needs](../../agent.py#L16315) and [fallback ranking](../../agent.py#L14944) use the same negative check as [basket verification](../../agent.py#L11226). A forced incompatible cart can be stopped even when the caller skips the ranking route. The existing price, ownership, approval and supply checks still apply.
- [Checkout tracking](../../agent.py#L2262) accepts a consecutive authenticated cart edit, approval and payment across tool counts. Integer steps, exact counts, explicit live replies and matching approval remain required on this path. [Changed totals](../../agent.py#L10435) recognize MXN, BRL, PLN, SGD, HKD and ZAR in addition to the prior currencies. The code performs no conversion. A lower quote in the original currency and an explicit invitation to retry retain their prior treatment.

## Why the selected bytes changed

The [second-read trial](refresh.py) crosses 12 shapes, three tools, two action limits and both directions of change using a Unicode field. The initial implementation ignored a new value when the second read identified the same SKU without repeating its category. This left the old value in `named_rows`. Of 108 graded rows, the original v20 completed 48 valid and 60 wrong purchases. The selected trial completed 30 valid and 24 wrong purchases, losing 18 valid purchases. Removing a dead alternative containing two backspace bytes in the request parser had no effect on any of the 144 rows.

The [first refresh fix](out/trial.json) restored the 18 valid purchases and blocked the remaining wrong ones. It also changed 12 of the 36 ambiguous observations. The [guarded fix](out/trial-final.json) ignores malformed partial values and invalid category types. The [actual files](out/refresh.json) preserved all 48 valid purchases, prevented all 60 graded mismatches and left the selected trial's 36 ungraded action sequences unchanged. The original plan and the failed variants remain available. The [builder](builder.py) reconstructs the corrected bytes and compares them with the committed source before running the shared gate.

## Results and limitations

Each count below comes from a distinct scripted panel. The paired results use the same inputs and grading for both files. Cases overlap in purpose and cannot be summed into a race score.

| Panel | v20 | v21 | What was retained |
| --- | ---: | ---: | --- |
| [Controlled selection](../v21-plan/out/fields21.json), valid / wrong | 17 / 29 | 42 / 0 | All 17 previously valid, 25 recovered |
| Forced cheap cart, valid / wrong | 15 / 29 | 15 / 0 | 29 blocked, zero recovered |
| [Changed detail schema](../v21-plan/out/source21.json), valid / wrong | 16 / 16 | 16 / 0 | Both nested schemas and two budgets |
| [22 public entries](../v21-plan/out/entry21.json), valid / wrong | 6 / 8 | 6 / 4 | All 22 completed, 20 extra model requests |
| [232 payment cases](../v21-plan/out/checkout.json), adverse repeats | 72 | 54 | All 64 required retries |
| [120 width and currency cases](../v21-plan/out/extended.json), adverse repeats | 70 | 0 | All 20 required retries |
| [20 fresh public entries](out/independent.json), valid / wrong | 7 / 5 | 7 / 2 | All 20 completed, 15 extra model requests |
| [76 fresh payment cases](out/independent.json), adverse repeats | 32 | 4 | All 20 required retries, unchanged request count |
| [36 fresh approval and detail cases](out/authority21.json), valid / wrong | 12 / 8 | 12 / 0 | All completed, no extra contacts |

[Fresh store tests](independent.py) include a two-SKU store, a hidden glaze preference, incomplete details and a model that repeatedly proposes an incompatible product. Three changed orders cost five additional loop requests each, or $0.00075 per changed episode at the scripted rate. The same cost pattern appears in four changed public entries from the plan. Those orders ended in declines. One new store still had an eligible alternative. Blocking a bad purchase does not establish a correct decline. Two fresh errors and four planning-panel errors remain on opening-only stores.

The fresh payment panel includes 60 full episodes and 16 injected post-attempt edits. All 60 episodes finished. The four remaining adverse repeats follow a replayed approval, a replayed payment and two cached cart refreshes. The [approval checks](authority21.py) cross explicit refusals, omitted approval, corrected preferences, changed quotes, empty stock and truncated or stale updates. The first fixture used the wrong remaining-step argument and generated negative step numbers. Its results were discarded. The runner now checks the initial step and every wire step. The earlier [display panel](../v21-plan/out/display.json) still has eight unsupported orders, and [ten unresolved overlaps](../v21-plan/out/overlap21.json) remain. **Hold release.**

## Build verification

The [shared gate](out/build.json) passed 422 comparisons. The [static audit](out/originality-source.json) found 1,376 of 1,376 reachable definitions and zero unexplained matches across 113 comparisons and 98 distinct peer hashes. A new peer record appeared while the tests ran. The repeated scan on both files increased the comparison count from 112 to 113 and retained the same number of distinct peer hashes. The inherited identity findings are recorded separately by the shared gate. [Verification](out/verified.json) checks 1,212 unchanged methods, six changed methods, four additions and two introduced state fields.

The [source](out/source.json) and [distribution](out/distribution.json) retain 523 observations, 504 of 511 graded correct, 211 supported orders, zero prohibited orders in those nine suites, 2,367 scripted calls and 27 matching execution traces. The [older histories](out/history-source.json) preserve 65 exact results out of 74, including 40 credited orders and four credited declines. The nine existing boundaries remain. Replay stops at the first differing request. The [isolated interaction check](out/interactions21.json) matched all 29 choice and 71 supplemental rows for v6, v20 and both physical files. The [v20 comparison anomaly](../v20-build/README.md) remains unexplained.

The first reporting pass read the restored plan hash after leaving the measurement context. Verification stopped on that mismatch. The [physical runner](physical.py) now hashes the file bytes it measured. All 33 panels were repeated on both paths. Each non-timing result digest matched the first run, including the fixed alternatives. Timing digests also matched. On 21 paired cases median CPU and elapsed deltas were +0.2490 and +0.3321 ms per case on source, +0.0685 and +0.7781 ms on distribution. Separate limit medians were +1.7134 and +1.3039 ms, within the 20 ms review threshold.

The [540-task paid simulation](../../../../notes/race52-57-simulation-Codex/results-Codex.md) measures v20. V21 has no new paid evaluation, practice run, official qualification result or submission.

## Reproduction

Run in `private/oro`. The plan and control commits are pinned. The retained checks use existing local recordings. The fast verification compares all saved hashes and decision results. Full remeasurement below uses the physical implementation files and an unchanged checkout of the public interface reference. Timings and the peer inventory can change. If the working files have advanced, use the v21 build revision.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v21-build
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/refresh.py" --early | cmp - "$z/out/trial.json"
python3 -IB "$z/refresh.py" | cmp - "$z/out/trial-final.json"
python3 -IB "$z/refresh.py" --physical | cmp - "$z/out/refresh.json"
for op in independent authority21 interactions21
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
  for op in prior intersections interface replay reversal timing authority choice16 stock16 entry16 payment challenge choices shortages shop17 groups17 width17 dialogue inventory endings fields21 entry21 source21 permission21 duty21 shadow21 checkout display extended paths21 scope21 reach21 overlap21
  do
    python3 -IB "$z/physical.py" "$label" "$op" "$paid"
  done
done
```

[builder.py](builder.py) is the source-to-distribution build step. [freeze.py](freeze.py) invokes the shared version writer after verification and a fresh peer comparison. The writer refuses to overwrite an existing version.
