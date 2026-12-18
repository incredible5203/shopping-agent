# fork_4 v17 build and verification · December 18, 2026

The [v17 decision](../../update-plan-agent-v17-2026-12-18.md) at `73049d7768a1e7a66052c697d2798442e1e002c3` selected BDNQU. [Source](../../agent.py) `bd8b0514a6bb3a5b6fb58b435fa5998b895e6c56` and the [distribution](../../dist/agent.py) match the selected 866,561 bytes, SHA-256 `434661872a8388a73974fbcbed2c7cee798a0fcd6b25e7db61c22cf8eeef919c`. This leaves 33,438 usable bytes below 900,000. The fallback is [v16](../../agent_v16.py) at `2d1798417503a681f54d2015e2e0544dac5581ba`. Its source, distribution and freeze were compared before changing the working files.

## Implementation and rollback

- [Choice replies](../../agent.py#L2365) record whether the latest choice response defers this offer. The [classifier](../../agent.py#L17225) checks the direct response and the identified offer under the existing single-listing contract. Explicit waiting, leaving it on the shelf and a different basic color can invalidate earlier citations. A subsequent recorded reply recomputes the narrow flag. [Gate admission](../../agent.py#L17217), the [last contact](../../agent.py#L17316) and [proof checks](../../agent.py#L17343) read the same state. Keep the existing approval, withdrawal, message scheduling and order key rules. Roll back the choice writer, classifier and three readers together if a correction loses a valid order.
- [Grouped reads](../../agent.py#L1726) account for verified, ordered, same-tool responses before individual rows are extracted. [Only the stock evidence check](../../agent.py#L2397) can apply this offset. The real request counter, step log, payment gates and pacing still use the original values. The previous explicit replacement rule and unchanged-listing test still apply. Revert the offset writer and reader together if a legitimate recovery is suppressed.

## Verification on the physical files

The [verification record](out/verified.json) binds all 25 comparison panels per file, the [source](out/source.json) and [distribution](out/distribution.json) broad suites and the independent checks below. Both files retained 523 observations, 504 of 511 graded correct, 211 supported purchases, zero prohibited orders on the nine broad suites and 2,367 scripted requests. All 37 variants, four interactions, 27 executions and 16 post-attempt traces passed. The [historical comparison](out/history-source.json) reproduced 65 exact results across 74 inputs, with 40 credited purchases, four credited refusals and nine prior stopping boundaries. No new credit was established. Replay ends at the first changed request.

The [shared gate](out/build.json) passed 416 comparisons. The [static audit](out/originality-source.json) matched across both files, reached 1,371 of 1,371 definitions and found no new collisions or unexplained matches. The peer inventory moved from 105 records and 90 distinct hashes in planning to 106 and 91 at build time. The shared comparison count increased by one. The candidate hash and every other gate value matched the selected trial, apart from the physical artifact path. Median additional CPU and elapsed time per case were +0.0445 and +0.1411 ms for source, +0.4385 and +0.9124 ms for distribution. The separate limits medians were +0.0028 and −2.8079 ms. These are local timings.

## Independent development controls

| Experiment | Frozen v16 | Physical v17 on each file |
|---|---|---|
| [80 full wall-clock shopping episodes](out/dialogue.json) | 34 unsupported orders, 20 supported purchases, 76 endings | 10 unsupported, 20 supported, 76 endings. The same 124 contacts, 30 additional scripted inference calls. |
| [68 bounded stock continuations](out/inventory.json) | Eight prohibited repeats on verified groups and 20 supported recoveries | Zero of those eight repeats, 20 supported recoveries and the same 68 model calls. Eight more continuations stop before the scripted second payment. |
| [44 full stock episodes](out/endings.json) | Eight prohibited repeats and 14 supported recoveries, all 44 finished | Zero of those repeats, 14 supported recoveries, all 44 finished. Two additional scripted calls per prevented repeat. |

The [dialogue fixture](dialogue.py) varies a two-word product, Swiss francs, reordered objections and corrections, old or combined proof lines, cancellation and an ending notice. The 24 changed episodes stopped before the cart edit. The remaining ten unsafe orders include two conditional totals, two indirect postponements and six objections to an abbreviated follow-up. Both versions notified and declined in all four ordinary no-stock cases. Four other episodes remained open on both versions after cancellation with a required notification. In those four, [withdrawal](../../agent.py#L10530) sets the cancellation state and [model admission](../../agent.py#L1986) blocks the end-stage calls before a notice can be proposed. Three still had message room. The fourth had already spent the allowance. The instrumentation preserved all original wire actions, message text, costs and outcomes.

The [bounded inventory fixture](inventory.py) varies group width, order, mixed tools, dropped results, 422 fallback, 503 retry, replay flags, explicit exemptions, refreshed price and stock, changed basket, cancellation and two replacement rules. Its script ends after the second payment attempt. An omitted payment is not evidence that the full agent would finish. The eight gains apply only to the two verified replacement rules. Mixed, incomplete, untrusted or changed groups remain outside the additional protection. Their unchanged transmissions are unresolved unless separately supported.

The [full episode fixture](endings.py) follows normal dispatch to an ending. The [initial scenario grade](out/initial-endings.json) flagged a lost order and two unexpected changes. At a ten-step limit the shopper's store received only the pre-checkout group. Neither the conditional reservation nor the price update scheduled for a second group was delivered. Both episodes were identical to the mandatory replacement case. We recorded the actual delivery, reran both versions and checked every original row digest with the new annotation removed. All matched. The corrected grading uses the information actually returned. At the same limit a reservation delivered in the first group still permitted purchase. With 14 and 24 steps a later reservation was delivered and both purchases were preserved. Changed-price and unspecified-policy outcomes remain outside the supported count.

These panels overlap and have different grading scopes. A completed decline needs separate evidence of justification. The release hold remains. No paid inference, wallet operation or submission was performed.

## Reproduction

Run at the build revision from the private repository with CPython 3.12 and assertions enabled. Use the existing local recordings. The first command verifies the saved results. Run the longer checks sequentially. The [builder](builder.py) writes the distribution and a fresh shared report. The [freeze writer](freeze.py) is a one-time operation for a verified committed build. It refuses to overwrite an existing version. Timings and peer inventories can change.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v17-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
for test in dialogue inventory endings
do
  python3 -IB "$z/$test.py" | cmp - "$z/out/$test.json"
done
for label in source distribution
do
  path=$f/agent.py
  if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
  python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/retained.py" "$label" static
  for test in panels prefixes matrix interactions decisions limits trace history collect
  do
    python3 -IB "$z/retained.py" "$label" "$test" "$recordings"
  done
  for test in prior intersections interface replay reversal authority choice16 stock16 answers16 entry16 displays16 payment challenge choices shortages shop17 groups17 width17 customer17 sequence17 follow17 schedule17 paths17 scope17
  do
    python3 -IB "$z/physical.py" "$label" "$test" "$recordings" | cmp - "$z/out/$test-$label.json"
  done
  python3 -IB "$z/physical.py" "$label" timing "$recordings"
done
```
