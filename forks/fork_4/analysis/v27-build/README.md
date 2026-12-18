# fork_4 v27 build and physical checks · December 18, 2026

[Plan](../../update-plan-agent-v27-2026-12-18.md) · [Approved comparison](../v27-plan/out/verified.json) · [Source checks](out/source.json) · [Distribution checks](out/distribution.json) · [Verification](out/verified.json)

## Identity and change boundary

Source commit `92829c12047b63fdb6674c6eeefe9b452d8cd761` implements the selected `RAF` trial from `96fef2fa80b23b6e639244da1bccf6614a3cc3ee`. [Source](../../agent.py) and [distribution](../../dist/agent.py) are identical at 897,749 bytes with SHA-256 `ec474d6658ab4fb96af2c5dfbeb14dec18eb80a4b3081d812955ca0c007a7abf`. This adds 1,027 bytes to [v26](../../agent_v26.json) and leaves 2,250 usable bytes under the exclusive 900,000-byte limit.

* [The transport](../../agent.py#L1692) marks one safe 400/422 group rejection if earlier attempt and step counts agree. [The field reader](../../agent.py#L2432) tolerates the resulting single offset only for a current, explicitly nonreplayed integer step with no discarded group results. Global, payment and confirmation clocks stay unchanged.
* [The order gate](../../agent.py#L17599) asks a precise question before sending a narrow set of bare cart and purchase proposals. The existing single permission duty, disclosure exclusions, available contact, current order key and approval reader stay in force.
* [The one-contact interview](../../agent.py#L2444) checks an alternate fabric offer, Jute and two recognized alternatives that both exclude the listed fabric. It preserves the limited scope of the existing interview.
* The [method index](../v27-plan/out/split27.json) gives three changed methods, 1,221 unchanged indexed members and one new state field, `rejected_read`. The broader veto, replacement, empty-cart, payment and contact allocation experiments remain outside v27.

The [build gate](out/build.json) passed 434 comparisons. Maximum structural and prompt Jaccard against unpublished peers were 0.413524 and 0.769127 respectively. After the size check, [source](out/originality-source.json) and [distribution](out/originality-distribution.json) passed 124 comparisons over 108 distinct team hashes with zero unexplained matches. All 1,378 functions have a static path.

## Independent observations on the actual files

[Independent inputs](independent27.py) compare the v26 archive, each isolated change and both physical files. Each file reproduces its isolated change on its own input family. The [crossed test](cross27.py) separately compares v26, R, A and both physical files. The 486 observations include 36 bounded branches. These local, scripted checks provide no paid or race score.

| Family | Cases | Supported purchases v26 → v27 | Wrong purchases v26 → v27 | Simulated model calls v26 → v27 |
| --- | ---: | ---: | ---: | ---: |
| [Read and write paths](out/new-groups.json) | 54 | 16 → 16 | 28 → 20 | 0 → 0 |
| [Order questions](out/new-orders.json) | 240 | 4 → 20 | 2 → 2 | 2,130 → 2,066 |
| [Fabric replies](out/new-fibers.json) | 156 | 26 → 26 | 28 → 7 | 1,014 → 1,014 |
| [Preference with later approval](out/cross27.json) | 36 | 4 → 8 | 4 → 0 | 40 → 16 scripted gate requests |

The first three sets finish all 450 cases on both versions. None loses a graded valid purchase, adds a graded adverse purchase, opens a completed case or increases requests. The crossed set stops at attempted checkout. Withheld purchases receive no inferred success.

1. **Transport.** Two visible reads were grouped after an initial single read. Only 12 rejected-group cases changed internal results. Four correct purchases retain their wire. Eight wrong purchases become false declines. All 20 remaining wrong orders were already present. Four follow a successful group, where the attempt count trails the completed step count. The other 16 follow replay, missing marker, noninteger step or additional metadata. A rejected write leaves two compatible carts declined in both versions. A new transport fix must distinguish these causes and preserve payment and confirmation provenance.
2. **Approval.** The sent question changes in 80 cases. Sixteen newly valid orders have an explicit grant. The 16 changed ungraded cases receive a replay marker or string step after the clearer question. They retain the same first action and final decline without buying. The two graded wrong purchases are unchanged. They follow a direct, unmodified order question and an affirmative plus a withdrawal. The independent single-question path still needs its own veto. Four other ungraded baseline checkouts remain visible on the direct question with replay or string step. Do not infer consent validity from the replay flag alone.
3. **Fabric.** The 21 removed purchases stop before the edit. The customer message remains identical. Five unmatched Bamboo replies and two affirmatives to the compound linen-or-wool proposal still allow the unrelated tweed product. Keep pairs including the listed fabric, rewrites, conditional language and an actual buyer selection distinct.
4. **Interaction.** R alone blocks the four mismatches. A alone gains four matching orders but leaves those mismatches. Together they retain all eight supported orders without submitting the mismatches. Four otherwise matching cases still receive an affirmative but cannot bind a rewritten question to the exact confirmation clock after a group rejection. Keep the independent authority check pending stronger evidence.

## Retention and remaining risk

[Source](out/panels-source.json) and [distribution](out/panels-distribution.json) each reproduce 103 planned jobs and three additional checks on visible reads, contact timing and empty-cart counterexamples. [The runner](physical.py) routes the selected input to the real path and checks each result against the approved digest. The initial adapter imported some legacy controls before selecting RAF. Its physical path assertion stopped those checks. After setting the selected identity before import and handling the real file stem, the affected controls ran again against both files with unchanged expectations.

[The strict suite](out/source.json) keeps 504 correct out of 511 graded in 523 observations, 211 supported purchases, zero prohibited orders in this suite, 2,367 requests and 27 matching traces. The old approval and event digests pass. The 578 closure and 226 reserve checks are unchanged. [The 74 older histories](out/history-source.json) match 65 episodes exactly, including all 44 credited. Nine stop at the model boundary. No suffix was reused. The [paired v26 simulation](../v26-eval/README.md) remains the paid reference. In the [controlled reconstruction](../v27-plan/out/visible27.json) the five mismatching submissions under injected read rejection fall to zero, while [the wider replay](../v27-plan/out/coverage27.json) retains 283 supported submissions. These are conditional results. Original rejected requests and private agent state were absent from the paid logs.

The common median timing deltas were +0.4882 ms per case on source and +2.1004 ms on distribution. Across eight paired 21-case rounds, CPU and elapsed medians were +0.0328 and −1.5072 ms on source, −0.4999 and +0.1117 ms on distribution. All were below the 20 ms review threshold.

**Release remains on hold.** The [remaining case ledger](../v27-plan/out/remaining27.json) still includes 12 conflicting approvals, 18 conflicting purchases under simultaneous order and ending duties, nine unfinished waits and 30 risky repeat transmissions in the 252-case payment panel. The latter includes 14 noncontractual string steps and tests attempted requests, without proving duplicate charges. The seven retained misses against v0 concern qualified grants, spending limits and conditional free delivery. Correct-cart declines, unavailable contact slots, wrong ownership, ranking and recovery remain open. No automatic purchase or replacement was enabled. A future paid comparison must remeasure the 164 false declines and the cost concentration on the 89 mismatching carts.

## Reproduce

Use the private repository on the v27 build and verify saved evidence before regenerating anything. Regeneration needs a disposable checkout, the older local recordings and corresponding peer inventory. Timing and peer counts can change. [The freeze writer](freeze.py) is a one-time operation after verification and commit.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v27-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
lab=/tmp/oro-f4-v1/v27-build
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
for op in groups orders fibers
do
  python3 -IB "$z/independent27.py" "$op" > "$z/out/new-$op.json"
done
python3 -IB "$z/cross27.py" > "$z/out/cross27.json"
python3 -IB "$z/verify.py"
```
