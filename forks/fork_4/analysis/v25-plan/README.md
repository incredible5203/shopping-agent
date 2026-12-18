# Offline investigation of fork_4 v24 · December 18, 2026

[Decision and rollback criteria](../../update-plan-agent-v25-2026-12-18.md) · [Frozen control](../../agent_v24.json) · [Verified case comparisons](out/verified.json)

[`candidate25.py`](candidate25.py) reconstructs the committed source, distribution and archive at `233e12b603526ea23f27974d192220200b673d82`. All experiments write to a disposable directory. [`anatomy25.py`](anatomy25.py) pins the final variant `SPAGDBYKRNQHT` and indexes both sides, including the separate environment receiver. The active files remain v24.

## What to inspect

| Labels | Experiment |
| --- | --- |
| S, P, SP | Preserve already recognized listing, permanent withdrawal and required-exit warnings across a matching edit. W carries generic failures. E accepts selected string timestamps. Both W and E fail preservation checks. |
| A, G, D | Bounded exact compound and category answers, per-component stop checks, guarded `-stop` handling and additional long-path controls. X allows substring matches. U blocks any cleared term. |
| B, Y, K, R, N | Blank answer, unresolved affirmative, different short value, replacement and directive. Q gates selected checks on the first word of the question. H requires the whole value-seeking question structure. |
| T, V | Three specific listing descriptions compared with a blanket unequal-spelling rule. |
| `SPEAGDBYKRNT`, `SPAGDBYKRNQT`, `SPAGDBYKRNQHT` | Early intervention, rejected first-word pilot and selected disposable combination. Only the last is selected. |

* [`screen25.py`](screen25.py) runs isolated, interacting and adverse cases. [`probe25.py`](probe25.py) checks every baseline observation against the previous signed-off comparisons before calculating changes. `new-` reads v24 physical cases. `built-new-` reads the preceding build cases through the v24 plan. `fresh-` and `final-` refer to older development panels. The two Q variants are paired in the 30 final panels. [`counter25.py`](counter25.py) adds 270 receipt paths, 96 replies and 28 offers. A recorded change can affect only internal state. Combine the base rows with each arm's `changes` before checking grade, cost, wire and completion.
* [`questions25.py`](questions25.py) and [`prompt25.py`](prompt25.py) change the question before dispatch, assert the actual transmitted wording and keep the listing and receipt fixed. The resulting 120 and 140 episodes include open, proposed, incompatible, ambiguous and multi-option wording. [`preserve25.py`](preserve25.py) records the first differing reserve action and the full closure and reserve digests.
* [`batch25.py`](batch25.py) schedules 36 inherited jobs, 11 diagnostic jobs and 30 case panels. [`carry25.py`](carry25.py) retains the original drivers, replacing only the final experimental input, then compares results after identity substitution. [`width25.py`](width25.py) independently verifies the older flag difference. [`overlap25.py`](overlap25.py) separates receipt type from persistence after edits. [`carryprice25.py`](carryprice25.py) tests existing retry permissions.
* [`paths25.py`](paths25.py) and [`reach25.py`](reach25.py) compare the same 74 recordings and stop at changed requests. [`controls25.py`](controls25.py) runs the common checks. [`window25.py`](window25.py), [`edit25.py`](edit25.py) and [`window25a.py`](window25a.py) instead inspect the original v20 actions for 540 tasks. The last observer measures after the first surviving defective addition and immediately before the recorded terminal request. Public information supplies the projection. The simulator scores it offline. No changed request receives a recorded continuation.
* [`post25.py`](post25.py) and [`detail25.py`](detail25.py) are seeded experiments with controlled store feedback. They use actual action dispatch and no live inference. Correct finalization, safety of the next attempted transmission, supported orders and justified refusals are distinct outcomes. Counts overlap across panels.
* [`verify.py`](verify.py) reconstructs pins, methods, comparisons, rejected alternatives, per-task transitions and result hashes. It checks every final panel against its isolated unit or requires no changed row for unrelated panels. All inspected examples are development data. Save independent checks for the next physical build.

## Reproduce

Run from `private/oro` with the current files still at v24. The first verification uses the saved records. For regeneration use a disposable checkout with local recordings available. Peer sets and timing samples can change. Inspect differences before updating any reference. Keep assertions enabled.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v25-plan
lab=/tmp/oro-f4-v1/v25-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
pilot=SPAGDBYKRNQT
trial=SPAGDBYKRNQHT
mkdir -p "$lab"
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/candidate25.py" base "$pilot" "$trial"
python3 -IB "$z/screen25.py" 7
python3 -IB "$z/questions25.py" BYKR AGDBYKRN SPEAGDBYKRNT > "$z/out/pilot-questions.json"
python3 -IB "$z/questions25.py" BYKRQ AGDBYKRNQ > "$z/out/revised-questions.json"
python3 -IB "$z/questions25.py" AGDBYKRNQ "$pilot" > "$z/out/questions.json"
python3 -IB "$z/prompt25.py" "$pilot" > "$z/out/pilot-prompt.json"
python3 -IB "$z/questions25.py" AGDBYKRNQH "$trial" > "$z/out/final-questions.json"
python3 -IB "$z/prompt25.py" AGDBYKRNQH "$trial" > "$z/out/prompt.json"
python3 -IB "$z/preserve25.py" S P E SPE SPEAGDBYKRNT > "$z/out/pilot-preserve.json"
python3 -IB "$z/preserve25.py" "$pilot" > "$z/out/preserve.json"
python3 -IB "$z/preserve25.py" "$trial" > "$z/out/final-preserve.json"
python3 -IB "$z/batch25.py" "$recordings" 8
for arm in "$pilot" "$trial"
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls25.py" "$arm" static > "$z/out/originality-$arm.json"
  python3 -IB "$z/controls25.py" "$arm" scan "$recordings"
  cp "$lab/$arm-scan.json" "$z/out/gate-$arm.json"
  python3 -IB "$z/controls25.py" "$arm" history "$recordings" > "$z/out/history-$arm.json"
  for name in panels prefixes matrix interactions decisions limits trace
  do
    python3 -IB "$z/controls25.py" "$arm" "$name" "$recordings"
  done
  python3 -IB "$z/controls25.py" "$arm" collect "$recordings" > "$z/out/$arm.json"
done
python3 -IB "$z/verify.py" > "$lab/verified.json"
```

Pass job names after the worker count to rerun selected cases. Failures write to `$lab/<name>.log`. No paid calls, qualification, registration or submission are required for these checks.
