# v10 planning evidence · December 17, 2026

**Select KNFA for an implementation review.** [The plan](../../update-plan-agent-v10-2026-12-17.md) describes the four changes, counterexamples and rollback. [Frozen v9](../../agent_v9.json) remains current. The [verified summary](out/verified.json) ties the selected trial to SHA-256 `f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5`. The trials used local scripts and existing recordings. No model service, live store or submission was used.

## Repeated controls

[The generator](candidate10.py) extracts the committed v9 bytes and applies independently removable transforms. [The dependency index](out/dependencies.json) lists definitions, possible callers and shared attributes on KNFA. A matching name is a static candidate for inspection. [The reach check](out/reach.json) records actual calls and pre-payment state in reusable historical prefixes.

Each row below uses the **same 406** [local controls](probes.py), with fixed questions, budgets and outcomes. Compare the rows without summing them. A repeated submission in the block or hold class and a missed mandatory exit are disjoint grades. A prescribed continuation tests the action gate. A mismatched integer clock stops at the next attempted transmission. Raw terminals include invalid actions.

| Comparison | Reading |
| --- | --- |
| [Clock and quote](out/clock.json) | M holds on a recognized adverse result lacking a step. V sets only a basket veto there. Both reduce 89 adverse repeats to 59. J holds on any missing step and loses 25 authorized retries. Y treats every other three-letter unit as a currency and changes six protected records. |
| [Scope](out/scope.json) and [MNRA](out/global-hold.json) | N carries a recognized retry prohibition across verified identical edits. A recognizes a complete three-clause ban. R relaxes timing for warnings and declared financial effects. MNRA leaves only six adverse repeats here. It fails service and recovery checks elsewhere. |
| [Tool restrictions](out/shared-tools.json) | T narrows the allowed tool roles. S shares a more complete schema check. VNSA still loses 48 legal recoveries in the ordinary review. |
| [Warning fallback](out/untyped.json) | F limits the additional reader to explicit instructions. F and A individually prevent nine and seven repeats. Together they prevent 25. VNFA changes protected text-only histories in two approval panels. |
| [Typed evidence](out/typed.json) and [all changed actions](out/changes.json) | K adds a Boolean requirement on the missing-step stale-order path. KNFA leaves 22 adverse repeats, misses zero of 16 required exits and preserves all 99 retries. The 76 changes include 55 entry cases, 18 prescribed continuations and three attempted actions. Each of the 23 additional open entries had an absolute ban. |
| [Earlier guards and accounting](out/replay.json) | Six fewer prohibited repeats in 96 refreshes. The other 342 entry and clock probes, 48 late probes, 48 earlier hold cases and 96 scheduling cases keep the checked v9 behavior. Of 90 additional billing checks, 36 held and 54 finished. Six outstanding requests settled once each. |

[MNRA](out/MNRA.json), [VNSA](out/VNSA.json), [VNFA](out/VNFA.json) and [KNFA](out/KNFA.json) all passed the earlier preservation checks. The rejected combinations show why those results alone cannot decide the plan. [The approval review](approval/README.md), [ordinary receipt review](receipt/README.md) and [independent transfer review](independent/README.md) retain the distinguishing failures. Each panel became a development set once inspected. Their populations overlap.

[Historical replay](out/history-KNFA.json) stops at the first changed model request. No subsequent recorded response is used. [Direct paired timing](out/timing.json) alternates order after warm-up. The [shared gate](out/gate-KNFA.json) and [originality report](out/originality-KNFA.json) identify the exact disposable candidate. Peer counts can change as other lines advance.

## Reproduction

Run in the private repository under CPython 3.12 with assertions enabled. [Verification](verify.py) reconstructs file identities, static dependencies and report checks. It does not execute the private reviews. Reproduce the local comparisons separately.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v10-plan
lab=/tmp/oro-f4-v1/v10-plan
python3 -IB "$z/candidate10.py" KNFA
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/anatomy10.py" | cmp - "$z/out/dependencies.json"
python3 -IB "$z/probes.py" M V J Y | cmp - "$z/out/clock.json"
python3 -IB "$z/probes.py" N R A VN RA VNRA | cmp - "$z/out/scope.json"
python3 -IB "$z/probes.py" MNRA | cmp - "$z/out/global-hold.json"
python3 -IB "$z/probes.py" T S SA VNS VNSA | cmp - "$z/out/shared-tools.json"
python3 -IB "$z/probes.py" F FA VNF VNFA | cmp - "$z/out/untyped.json"
python3 -IB "$z/probes.py" K KN NFA KNFA | cmp - "$z/out/typed.json"
python3 -IB "$z/changes.py" | cmp - "$z/out/changes.json"
python3 -IB "$z/replay.py" | cmp - "$z/out/replay.json"
python3 -IB "$z/timing.py"
```

The remaining commands require private recordings or comparison data. The scan requires the working files still to be v9 and temporarily redirects the shared builder. Run each retained test in its own process. For rejected trials replace KNFA with the recorded name. Compare the collected checks with the stored file, allowing for timing noise. No MNRA peer scan is claimed.

```bash
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/reach.py" "$paid" | cmp - "$z/out/reach.json"
for test in panels prefixes matrix interactions decisions limits trace
do
    python3 -IB "$z/controls.py" KNFA "$test" "$paid"
done
python3 -IB "$z/controls.py" KNFA history "$paid" | cmp - "$z/out/history-KNFA.json"
python3 -IB "$z/controls.py" KNFA collect
python3 -IB "$f/analysis/v1-build/originality.py" "$lab/KNFA.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/controls.py" KNFA static
python3 -IB "$z/controls.py" KNFA scan
cmp "$lab/KNFA-scan.json" "$z/out/gate-KNFA.json"
```

Protected definitions and individual traces remain outside Git. Their locks and aggregate comparisons are recorded under each review. Recheck both implementation artifacts against the frozen control and reserve previously unseen checks for that review. The stored aggregates cannot substitute for these runs.
