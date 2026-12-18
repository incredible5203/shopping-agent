# fork_4 v25 implementation and independent tests · December 18, 2026

[Decision](../../update-plan-agent-v25-2026-12-18.md) · [Approved trial](../v25-plan/out/verified.json) · [Build gate](out/build.json) · [Verified results](out/verified.json)

## Scope and identity

Source commit `ba6716e1d598b50153d26c536961af3087b25665` reproduces all 894,334 bytes of the experimental combination `SPAGDBYKRNQHT` approved in `28ee3ffe3c4749faae20edbdf8c034b7712f1cc5`. The distribution is identical. SHA-256 is `8bdbb4252171f1872ecef344d0fb966f00dd73cf672fd3d2d63a3775ab3dd588`. The increase from [frozen v24](../../agent_v24.json) is 1,788 bytes. The strict limit leaves 5,665 usable bytes.

* `Runtime.act` and `CartGate.payment_warning` retain a recognized warning across the existing exact same-line refresh and keep the release checks. No change to payment recognition, terms or the authority of string timestamps.
* `CartLines.field_answer` handles bounded exact compound values, polite answers and short category phrases with per-component instruction checks. `Runtime.act` guards failed preferences in the sole-contact ordinary interview. A whole-question check separates requests for a value from a proposal. Approval authority remains separate.
* `HrCore.check_duties` checks lilac, lavender and peach against the displayed basic color before an offer. Search, ranking, pagination and automatic substitution keep their existing code.

Four method bodies change, 1,220 indexed members remain identical, and no new method or persistent field is added. [`builder.py`](builder.py) checks the selected source and runs the shared builder. One initial peer read failed its digest check during a concurrent rebuild. We discarded that run. The local reader now retries an unstable input up to three times, accepting only a matching before-and-after digest. The shared builder still selects the peers and rechecks them before use.

## Independent observations

The [independent stores](independent25.py) exercise the v24 archive, the isolated approved unit, source and distribution on the same inputs. Each combined result matches the unit case by case. [Boundary cases](boundaries25.py) separately vary missing evidence, ambiguous ownership, approval and ending duties. Every case is scripted. The payment series includes injected continuations, and a prevented purchase alone earns no refusal credit.

| Independent set | Supported in v24 → v25 | Adverse fixture outcomes in v24 → v25 | Completed | Model requests in v24 → v25 |
| --- | ---: | ---: | ---: | ---: |
| [Materials and stop commands](out/new-materials.json) | 17 → 35 | 24 → 6 | 150 / 150 | 934 → 928 |
| [Actual buyer questions](out/new-questions.json) | 40 → 40 | 88 → 28 | 160 / 160 | 1,280 → 1,280 |
| [Payment responses](out/new-payments.json) | 85 → 85 | 72 → 40 | 55 / 385 | 2,910 → 2,910 |
| [Offer descriptions](out/new-offers.json) | 12 → 12 | 10 → 4 | 36 / 36 | 263 → 260 |
| [Approval variants](out/new-consent.json) | 6 → 6 | 0 → 0 | 42 / 42 | 411 → 411 |
| [Opening evidence](out/new-opening.json) | 23 → 23 | 4 → 4 | 52 / 52 | 312 → 312 |
| [Approval and ending duties](out/new-duties.json) | 9 → 9 | 36 → 36 | 63 / 72 | 608 → 608 |

All 330 injected payment continuations stop at the opportunity for a transmission. The 85 supported actions in that panel are retries. Of the 32 prevented repeats, 20 follow an unavailable listing, four follow explicit permanent removal, four an in-progress transaction with required exit and four a failed transaction with required exit. A plain discontinuation, explicit delivery wrappers, cached responses and string step values still require investigation. No newly lost supported retry or extra model call appeared.

The remaining material failures follow `Please hold off.`, an alternative or a condition introduced by `as long as`. Different short values following proposals, incompatible assent and open questions outside the recognized form still lead to purchases. Blue described as coral and yellow described as maroon account for four wrong offers. A missing inlay still permits purchase at four limits. [36 ownership probes](out/new-owners.json) preserve the same four edits, with zero grants of approval. These probes end at the attempted edit.

**Release is on hold.** The current-approval series alone misses the ordinary priced question. In the 72 duty cases a replayed affirmative or a contradictory pair leads to checkout in 36 cases on both versions. Nine requests with two duties and a wait reply remain unfinished. The nine dual-duty purchases on an affirmative are ungraded for successful fulfillment of both obligations. Neither the old nor the new agent is cleared for external use by this record.

[The 96-case authority comparison](out/new-authorization.json) holds the final message and response constant and traces the actual order key. When `HrCore.check_duties` rewrites a proposal, it sets `confirming_key`. The [runtime](../../agent.py#L2416) then rejects a replayed envelope and the [authority writer](../../agent.py#L10693) restricts the reply shape. Directly proposing the same question bypasses that binding. Both direct formulations can accept `Yes!` from a cached response or the first of conflicting fields. Reversing the field order can reverse the decision. The original stress test flags 12 checkouts across these three prompt sources and two limits. The controls retain 18 valid purchases and finish all 96. This comparison overlaps with the separate duty set.

### Contract review of the approval flags

The [review](out/review.json) preserves the raw stress labels and checks them against the local public reference at commit `6b63d706dbac84f74a270eea485ab93b7ec85afc`. See [registry lines 424–442](../../../../../../public/oro/subnet/validator/session_registry.py#L424) and [the same-action test](../../../../../../public/oro/subnet/tests/validator/test_session_registry.py#L126). The registry returns a cached result only for the same session step and identical action. A conflicting action is rejected. A replay marker on its own does not establish an invalid shopper authorization. The fixture injects the flag without an actual duplicate request. Treat it as a provenance probe. It does not justify rejecting all replays or accepting new grants after basket mutation.

Of the 36 flagged duty outcomes, **18 have conflicting replies** and 18 depend on the replay marker alone. In the 96-case trace, **eight have conflicting replies** and four are replay-only. The two sets overlap. In both sets the conflict cases are the confirmed defects. The original positive, negative and ungraded controls remain intact. Step strings and non-boolean replay values are robustness probes outside the documented single-action response shape.

## Verification method

[`physical.py`](physical.py) and [`measure.py`](measure.py) run 80 comparisons per file. Each compares either a physical execution or the actual text for the structural index. All 77 original jobs, the two additional question sets and the closure and reserve checks retain their planning references. The only approved increases of one simulated model call are `defer/4`, `suspend/4` and `refuse/4`. The fresh panels have no new per-case increases. The [separate replay](out/history-source.json) uses the same 74 histories, including all 44 credited episodes. Reuse stops at the first changed request. The [source](out/source.json) and [distribution](out/distribution.json) compare against the original plans and each other. [`verify.py`](verify.py) reconstructs the source, dependencies and result hashes. No practice-world execution, paid evaluation, qualification or submission is part of these runs.

## Reproduce

Run from `private/oro` on the committed v25 build. The first command using `verify.py` checks the saved evidence. Regeneration replaces local comparisons and requires a disposable checkout, original recordings and the appropriate peer inventory. Inspect timing and inventory changes before replacing the verified record.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v25-build
lab=/tmp/oro-f4-v1/v25-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
mkdir -p "$lab"
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/builder.py"
python3 -IB "$z/measure.py" "$recordings" 8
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
for op in materials questions payments offers consent
do
  python3 -IB "$z/independent25.py" "$op" > "$z/out/new-$op.json"
done
for op in opening duties owners
do
  python3 -IB "$z/boundaries25.py" "$op" > "$z/out/new-$op.json"
done
python3 -IB "$z/authorization25.py" > "$z/out/new-authorization.json"
python3 -IB "$z/review25.py" > "$z/out/review.json"
python3 -IB "$z/verify.py" > "$lab/verified.json"
```

The [freeze driver](freeze.py) recomputes peer fingerprints, checks every saved evidence digest against the committed build, then invokes the shared writer once. The existing version cannot be overwritten.

## Preservation result

The [build gate](out/build.json) passed 431 comparisons. The [source](out/originality-source.json) and [distribution](out/originality-distribution.json) agree across 120 comparisons with 106 distinct peer hashes. All 1,378 functions have a static path. No new method collision, newly unreachable change or unexplained peer match appeared. The common checks retain 504 correct out of 511 graded in 523 observations, 211 supported purchases, zero prohibited orders in that set, 2,367 requests, 27 matching traces and 65 exact replays out of 74. The paired common timing medians are +1.3773 ms and −1.8537 ms per case respectively. Coverage excludes live scoring.
