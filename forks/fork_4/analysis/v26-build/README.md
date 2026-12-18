# fork_4 v26 build and independent checks · December 18, 2026

[Decision](../../update-plan-agent-v26-2026-12-18.md) · [Approved trial](../v26-plan/out/verified.json) · [Build gate](out/build.json) · [Verification](out/verified.json)

## Scope and identity

[Source](../../agent.py) commit `981eb7f14618c6bef8d316615102dd9f489c0862` and the [distribution](../../dist/agent.py) reproduce `NJSUQPIXHT` from `c0eae7087696b35f88f581a15d48d62d17247e28`. The 896,722 bytes have SHA-256 `e5b523bf23afe4cea7d70ff92ae6b5a61da71b8e75876df026ed46387978a6ec`. Compared with [frozen v25](../../agent_v25.json) at `ba25b487e372a8214c0838ae59dddecc02f5d8c4` this adds 2,388 bytes. The strict limit leaves 3,277 usable bytes.

* `CartGate.message_evidence` applies a whole-statement veto to contradictory approval fields on an unbound order question without a simultaneous ending duty. The rewrite and general reply readers keep their own rules.
* `Runtime.act` carries narrowly recognized permanent withdrawal across the eligible delivery and cached-payment paths. Existing tests for the active basket key, evidence, release and renewed consent still apply. The ordinary single-contact interview also checks the actual fabric question, material answer and bounded holds.
* `HrCore.check_duties` checks specific incompatible basic colors in maroon and coral offers. No change to search, pagination, ranking, category profiling, contact reserve or automatic replacement.

[The method comparison](../v26-plan/out/anatomy26.json) leaves 1,221 indexed members unchanged, adds no method or tracked state and changes only the three methods above. After the size check, [source](out/originality-source.json) and [distribution](out/originality-distribution.json) passed 122 peer comparisons over 106 distinct hashes. All 1,378 functions have a static path. No new collision or unexplained peer match appeared. The shared build gate passed 432 comparisons.

## Additional observations on both physical files

[Independent inputs](independent26.py) exercise the v25 archive, each applicable isolated change and both physical files. Each v26 row matches its unit. The 644 observations overlap conceptually with the planning probes and include injected state. They do not form a single success rate. There were no new adverse actions, lost supported outcomes, changed ungraded wires or newly incomplete episodes under these checks.

| Set | Cases | Supported actions v25 → v26 | Adverse outcomes v25 → v26 | Finished on both | Simulated model calls v25 → v26 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Approval](out/new-grants.json) | 96 | 12 → 12 | 28 → 12 | 96 | 698 → 746 |
| [Approval and ending](out/new-duties.json) | 36 | Unscored affirmative controls | 18 → 18 | 27 | 307 → 307 |
| [Material questions](out/new-questions.json) | 224 | 40 → 40 | 100 → 36 | 224 | 1,792 → 1,792 |
| [Payment responses](out/new-payments.json) | 252 | 72 → 72 retries | 40 → 30 repeats | 36 | 1,900 → 1,900 |
| [Offer descriptions](out/new-offers.json) | 36 | 8 → 8 | 12 → 0 | 36 | 276 → 264 |

The [denial control](out/denial26.json) changes only the approval response on v25. In the 16 newly blocked cases, v26 matches the ordinary explicit denial in phases, actions, completion and simulated cost. Each uses three more loop requests and 0.00045 USD at the fixture rate. The only external change is the final decline in place of checkout. This does not establish that the decline earns credit. The separate offer probes remove 12 false descriptions as well as their associated purchases.

**Release remains on hold.** The 12 remaining approval errors split equally among a longer wait, hold and withdrawal. With simultaneous duties 18 conflicting purchases and nine unfinished waits persist. The interview still mishandles 16 multiple-choice answers, 16 unfamiliar “Jute!” answers and four affirmatives to an alternate question. Of the 252 payment observations, 216 are transmission probes. Remaining risky repeats include eight plain discontinuations, eight mandatory exits, eight in-progress messages and six permanent losses on string steps. Broader stock and withdrawal handling, changes to contact allocation and automatic basket replacement remain separate work. The [planning evidence](../../update-plan-agent-v26-2026-12-18.md) records adverse alternatives and rollback boundaries.

## Preservation

[Source](out/panels-source.json) and [distribution](out/panels-distribution.json) each rerun 95 planning jobs and four approval diagnostics. The physical runner routes the selected arm to the file on disk and verifies its hash and lookup. It compares full results with the pinned plan, storing a digest for each equal result and timing samples separately. The [common source](out/source.json) and [distribution](out/distribution.json) checks retain 504 correct out of 511 graded in 523 observations, 211 supported purchases, zero prohibited orders in this set, 2,367 requests and 27 matching traces. The 578 closure checks and 226 reserve checks are unchanged. Of [74 recorded histories](out/history-source.json), 65 reproduce exactly, including all 44 credited episodes. Replay stops at the first differing request. The other nine suffixes receive no inferred score.

Common timing medians were +0.3714 ms per case for source and −0.4389 ms for distribution. In the separate 21-case measurement, median CPU and elapsed deltas were +0.0462 and −4.3918 ms for source, +0.0235 and +0.5622 ms for distribution. These shared-host observations pass the 20 ms review threshold. The build checks use local fixtures and recorded histories. Paid inference is recorded separately.

## Reproduce

Run from `private/oro` on the v26 build. Check the saved record first. Regeneration needs a disposable checkout, the original private recordings and the corresponding peer inventory. Inspect timing changes before replacing any local result. The [freeze writer](freeze.py) is a one-time operation on a verified commit.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v26-build
lab=/tmp/oro-f4-v1/v26-build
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
for op in grants duties questions payments offers
do
  python3 -IB "$z/independent26.py" "$op" > "$z/out/new-$op.json"
done
python3 -IB "$z/denial26.py" > "$z/out/denial26.json"
python3 -IB "$z/verify.py"
```
