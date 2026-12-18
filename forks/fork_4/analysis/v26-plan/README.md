# Offline investigation of fork_4 v25 · December 18, 2026

[Decision, dependencies and rollback](../../update-plan-agent-v26-2026-12-18.md) · [Frozen control](../../agent_v25.json) · [Saved checks](out/verified.json)

[The experiment generator](candidate26.py) reads the three identical files from `ba25b487e372a8214c0838ae59dddecc02f5d8c4`. [The structural index](anatomy26.py) records class order, direct method references, reads and writes to tracked fields and the separate environment receiver. The source and distribution remain the frozen v25 files. All variant letters in this folder are local to this experiment.

| Trial | Question |
| --- | --- |
| A, C, K, N | Should any disagreement, an exact short negative, a negative prefix or a whole negative statement prevent a grant? |
| J, R | J leaves the already bound path and outstanding ending obligations alone. R removes authorization on the replay marker alone. |
| D, F, S, U | D and F extend delivery and cached warning handling. S and U narrow each to proven permanent stock loss. |
| W, E | W treats generic discontinuation as a carryover. E accepts selected string clocks. |
| Q, P, I, X, H | Vary open questions, proposals, the qualifier on assent, exact conflicting material names and hold or conditional replies. I refines Q and P together. |
| B, L | Broaden the single-word restriction with two different exception lists. |
| M, T, V | Model full color classes, five clear incompatible basic tones, or all spelling differences. |
| KJSUQPIXHT, NJSUQPIXHT | Rejected prefix pilot and selected bounded trial. The order of letters is an identifier. The generator controls transformation order. |
| Z, G | Further withdrawal and purchase-event experiments. These are isolated diagnostics outside the selection. |

## Evidence

* [Screen](screen26.py) and [batch](batch26.py) use identical graders and separate Python processes. [Probe](probe26.py) reconstructs the previous physical and planning controls, checks every base row and stores differences against that base. `physical-` names use the v25 build inputs. `new-`, `built-`, `fresh-` and `final-` names refer to earlier regression sets. [Negative examples](negative26.py) add approvals, actual questions, receipt continuations and close colors. For each label, overlay `changes` on the original rows. Some changes affect only a trace or pending state. The panels overlap.
* The 95 batch jobs cover 36 inherited runs, 13 diagnostics, one protected run and 45 comparisons. [Carry](carry26.py) runs the old drivers with just the selected input swapped. [Width](width26.py), [intersections](overlap26.py) and [repeated edits](carryprice26.py) explain the two older deviations and the cost of changing clock or withdrawal semantics. [Preserve](preserve26.py) identifies every changed action in the closure and reserve checks.
* [Object of a negative reply](scope26.py), [cost attribution](cost26.py), [the older approval digest](earlier26.py) and [two duties](end26.py) examine the paths where a broad veto fails. The denial control replaces the answer only at the permission writer. The ending experiment varies both the reservation and the simulated gate reader. The ordinary scripted reader always looks for an approval question when there is no choice step. It cannot itself produce the required ending notice.
* [Historical paths](paths26.py) and [contact reach](reach26.py) stop at the first changed request. The 74 older recordings never supply a changed suffix. The separate 540-task dataset is the pinned f4v20 local simulation in [paid21](../v21-plan/paid21.py). [Edit](edit26.py), [window](window26.py), [stage](window26a.py) and [grant](before26.py) record the earliest surviving error and resources before the final grant. [Branch](branch26.py) copies the simulated shop and sends new edits, cart checks, approval requests and purchases. The original control continues independently. Branches use public prefix evidence. Eligibility labels and hidden grades enter only the offline analysis. The checked branch asserts that the static fixture still returns the same product evidence. This assertion provides no recovery from changing offers. [Delayed corrections](post26.py) and [forced reads](detail26.py) exercise that limitation.
* [Verifier](verify.py) reconstructs identities, controls, recorded grades, additional requests, timing, protected outcomes, old outcomes and per-file hashes. A full differential run includes every retained regression and the standalone diagnostics. No observation here is a fresh race score.

## Reproduce

Run from `private/oro` while the working source and distribution are v25. Keep assertions enabled. Use a disposable checkout for regeneration with the existing local recordings. The saved checks require neither model inference nor registration. Changes in peer inventories and machine timing require review before replacing any record.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v26-plan
lab=/tmp/oro-f4-v1/v26-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
pilot=KJSUQPIXHT
trial=NJSUQPIXHT
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/candidate26.py" base "$pilot" "$trial"
python3 -IB "$z/screen26.py" 7
python3 -IB "$z/preserve26.py" D F DF E > "$z/out/pilot-protect.json"
python3 -IB "$z/scope26.py" KJ C NJ "$trial" > "$z/out/pilot-scope.json"
python3 -IB "$z/earlier26.py" KJ NJ "$pilot" "$trial" > "$z/out/earlier26.json"
python3 -IB "$z/earlier26.py" NJZ NJG NJZG "${trial}ZG" > "$z/out/revision26.json"
python3 -IB "$z/scope26.py" NJZ NJG NJZG "${trial}ZG" > "$z/out/revision-scope.json"
python3 -IB "$z/cost26.py" > "$z/out/cost26.json"
python3 -IB "$z/end26.py" > "$z/out/end26.json"
python3 -IB "$z/batch26.py" "$recordings" 9
for arm in "$pilot" "$trial"
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls26.py" "$arm" static > "$z/out/originality-$arm.json"
  python3 -IB "$z/controls26.py" "$arm" scan "$recordings"
  cp "$lab/$arm-scan.json" "$z/out/gate-$arm.json"
  python3 -IB "$z/controls26.py" "$arm" history "$recordings" > "$z/out/history-$arm.json"
done
for name in panels prefixes matrix interactions decisions limits trace
do
  python3 -IB "$z/controls26.py" "$trial" "$name" "$recordings"
done
python3 -IB "$z/controls26.py" "$trial" collect "$recordings" > "$z/out/$trial.json"
python3 -IB "$z/verify.py" > "$lab/verified.json"
```

Run `python3 -IB "$z/controls26.py" "$pilot" prefixes "$recordings"` separately to reproduce the rejected pilot's `approval` assertion. Its three changed observations are retained in [earlier26](out/earlier26.json). There is no passing full-suite report for that pilot. Name individual jobs after the worker count to rerun a subset. Failed jobs log to `$lab/<name>.log`.
