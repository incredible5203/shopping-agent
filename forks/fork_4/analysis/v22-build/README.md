# fork_4 v22 implementation and checks · December 18, 2026

[Decision](../../update-plan-agent-v22-2026-12-18.md) · [Frozen control](../../agent_v21.json) · [Build gate](out/build.json) · [Verification record](out/verified.json)

## Identity and scope

- Plan commit `3b20ada211dbfd7297527909fbec6d91c1c7e128` selected `OTPRADLHVY`. The [pinned generator](../v22-plan/candidate22.py) applies the changes to the frozen v21 input. The source commit is `0e1f59f1162fefcbc0d239f1750634307ff079a2`.
- [Source](../../agent.py) and [distribution](../../dist/agent.py) match the selected bytes exactly. SHA-256 `6d62cc5da8a83227d373fb4f349c4bf5512bbf05d397d8d81a0067c5196967d5`, 886,559 bytes, up 4,164 from v21 with 13,440 usable bytes left below the strict 900,000-byte limit. The v20 and v21 archives, records and gates are unchanged.
- [The shared builder](builder.py) read the committed source and passed 425 comparisons. Independent checks of [source](out/originality-source.json) and [distribution](out/originality-distribution.json) agree across 115 comparisons and 100 peer hashes. All 1,377 indexed functions remain reachable. No unexplained matches, new method collisions or new unreachable functions were reported.
- The [dependency index](../v22-plan/out/anatomy22.json) identifies seven changed method bodies and one new predicate. `Runtime.act` preserves a pending payment block across an identical cached edit and can use a current negative third reply despite incomplete earlier flags. It cannot grant consent on that basis. `HrCore.check_duties` and `CartGate.message_evidence` tie a clarified order question to a live, single response and the same order key. The temporary key is removed even if sending fails. The offer check also blocks specific false colors and delivery promises.
- `Loom.run` and `CartLines.field_details` retain explicit opening attributes in stores without another reader. `Loom.fixed_conflict` limits the early stop in `turns` and `end_episode` to a blocked single row with no recovery route. The broader ranking and automatic choice proofs remain excluded.

## Reproduced controls

[Physical execution](physical.py) routes the selected experiment to the requested file and the baseline to `agent_v21.py`. Other experimental arms remain disposable. The [source](out/panels-source.json) and [distribution](out/panels-distribution.json) records each cover 46 planning panels. Each deterministic result must match the pinned planning report before hashing. The timing check compares identical outcomes and measured limits. The older file-stem lookup is mapped by exact path because both physical files have the same name.

The [source suites](out/source.json) and [distribution suites](out/distribution.json) preserve 504 correct out of 511 graded in 523 observations, 211 valid orders, zero prohibited orders and 2,367 requests. All 27 traces match, including 16 after a purchase attempt. [Source replay](out/history-source.json) and [distribution replay](out/history-distribution.json) preserve the comparable portions of 74 recordings, 65 exact and 44 credited exact. No answer is reused past a changed request. Median paired deltas were +0.0228 / −0.3666 ms CPU and −0.0208 / −0.1878 ms elapsed per case for source / distribution. The separate retained medians were +1.5962 / −0.2798 ms. No review threshold was exceeded.

| Original panel | v21 → v22 | Preserved boundary |
| --- | --- | --- |
| [Checkout](../v22-plan/out/checkout.json) | 54 → 30 adverse repeats | 64 required retries, 200 finished, 32 injected edit boundaries and 2,124 requests |
| [Order questions](../v22-plan/out/permission22.json) | 4 → 16 valid purchases | No unauthorized orders or extra contacts, all 110 finished |
| [Initial listings](../v22-plan/out/opening22.json) | 14 → 4 wrong orders, 10 → 12 valid | 30 graded of 36, six unchanged ungraded cases, 18 additional requests in four cases |
| [Product displays](../v22-plan/out/display.json) | 8 → 0 wrong orders | 40 valid, all 128 finished |
| [Earlier shop check](../v22-plan/out/shop17.json) | Three flagged changes | Only the black offer for a white lamp at limits 3, 4 and 6 changed. All 17 supported orders and 82 completions remain. |

## Additional cases on the actual bytes

The [new fixtures](fresh22.py) and [boundary checks](boundary22.py) use the offline public entry point and controlled injections. The two physical files produce identical rows. Counts overlap across panels. A blocked order does not establish a correct decline.

| Check | v21 → v22 | Limits and cost |
| --- | --- | --- |
| [22 fastener cases](out/new-products.json) | 8 → 0 wrong orders, 9 → 11 valid | All finished. Four duplicate or ambiguous inputs remain ungraded and unchanged. Two late alternatives add three and four requests. Both remove the mismatched SKU and buy the eligible alternative. The late detail-read success at 17 steps is preserved. |
| [30 flask permissions](out/new-permission.json) | 0 → 4 valid, zero new unauthorized orders | 302 → 292 requests. A post-approval change to the required features costs three additional requests at each of two limits. Both cases decline. The two mixed order and end-message obligations remain open under both versions. |
| [18 cancellation and delivery boundaries](out/new-lifecycle.json) | Zero purchases, all finished | 120 → 112 requests. Includes cancellation before and after edits and replies, a stop at checkout, missing delivery, stale answer and late denial. Two interrupted sends check key cleanup at the exception boundary. The harness then cancels those probes. |
| [Eight desk fan offers](out/new-offers.json) | 2 → 0 false offers followed by purchase | One valid purchase preserved, all finished, 58 requests. At the longer limit the agent can ask about preferences instead of presenting the proposed offer. |
| [42 payment cases](out/new-payments.json) | 14 → 8 adverse repeats | All ten required retries including both releases retained. 32 completed episodes and ten injected edit observations, 374 requests. The eight remaining failures all involve CZK. |
| [16 paired currency probes](out/new-currency.json) | NOK repeats 4 → 0, CZK repeats 8 → 8 | Change only the currency in the same 6.72 receipt. The first three transmissions match. The eight CZK cases overlap the preceding row. |

The initial estimate for the wider payment fix remains limited by [the receipt parser](../../agent.py#L10444). It recognizes NOK and omits CZK from its explicit foreign-currency list. In every paired v22 case the NOK receipt marks the cart stale and the CZK receipt leaves it unmarked. This pre-existing gap is outside the approved changes to provenance and identical edits. Blindly treating any three letters as currency can prevent a legitimate retry. Retain the paired evidence for an isolated follow-up.

**Release remains on hold.** The 30 adverse repeats in the original panel, unrecognized currency, incomplete permission paths, omitted attributes and residual false declines remain open. No new paid evaluation, qualification or submission was run. The older 540-task simulation covers v20. No race score for v22 is inferred.

## Reproduce

Run from `private/oro` at the build commit with assertions enabled and the original local recordings available. [Verification](verify.py) checks the committed plan, both physical identities, report hashes, measured allowances, paired negative controls and frozen predecessors. It can run against archived reports without local replay data. The longer commands regenerate reports in a disposable checkout. Timing and the peer inventory can change.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v22-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
lab=/tmp/oro-f4-v1/v22-build
mkdir -p "$lab"
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/builder.py"
python3 -IB "$z/measure.py" "$recordings" 7
for label in source distribution
do
  file="$f/agent.py"
  if [ "$label" = distribution ]; then file="$f/dist/agent.py"; fi
  python3 -IB "$f/analysis/v1-build/originality.py" "$file" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/retained.py" "$label" static > "$z/out/originality-$label.json"
  for op in panels prefixes matrix interactions decisions limits trace
  do
    python3 -IB "$z/retained.py" "$label" "$op" "$recordings"
  done
  python3 -IB "$z/retained.py" "$label" history "$recordings" > "$z/out/history-$label.json"
  python3 -IB "$z/retained.py" "$label" collect "$recordings" > "$z/out/$label.json"
done
for op in products permission offers payments lifecycle currency
do
  suite=fresh22
  case "$op" in lifecycle|currency) suite=boundary22;; esac
  python3 -IB "$z/$suite.py" "$op" > "$z/out/new-$op.json"
done
python3 -IB "$z/verify.py" > "$lab/verified.json"
```

The [freeze driver](freeze.py) invokes the shared gate again and checks the committed build, evidence and v21 archive before writing the new version. It refuses to overwrite an existing version.
