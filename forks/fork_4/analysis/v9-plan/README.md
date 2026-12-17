# v9 planning evidence · December 17, 2026

**Use UPWCGH for the next implementation review. Keep release on hold.** The [plan](../../update-plan-agent-v9-2026-12-17.md) describes the scope, failure mechanisms, thresholds and rollback. The [verified summary](out/verified.json) binds these observations to [frozen v8](../../agent_v8.json) and the [trial generator](v9_arms.py). The trial SHA-256 is `e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f`. V8 remains the working version.

## Evidence map

| Check | What was varied and what survived |
| --- | --- |
| [First comparison](out/probe.json) | W and C extend the existing approval marker. Across 270 scripted entries they independently remove 12 and 24 adverse second attempts. WC removes 36. S compares the local action sequence on integer replies. E retains pending flags across exact refreshes. A applies to all marked statuses. L locks the lines even after corrections. L loses three required retries. |
| [Follow-up](out/follow.json) | T adds mistyped clocks to S. P includes pending language. P prevents six repeats among 96 refreshes and TPWC prevents 18. R checks ordinary warnings and prior terms. A separate service-clock challenge rejects R. |
| [First combination](out/trial.json) | G corrects the earlier terms check. H checks full one-use restrictions. These 438 cases alone do not measure their benefit. [Retained checks](out/TPWCGH.json), [the shared gate](out/trial-gate.json) and [originality](out/trial-originality.json) all passed on a candidate subsequently rejected. |
| [Late check](out/late.json) | After an edit or invited retry the service can return an earlier step. T loses eight v8 safeguards. U preserves both direct and local evidence. In 48 controlled dispatches UPWCGH loses none and withholds eight additional attempts. |
| [Corrected combination](out/corrected.json) | U alone prevents 18 of 54 adverse next attempts on the clock panel. UPWC and UPWCGH prevent all 54, with all 18 invitations and polls available. Six adverse attempts remain after refreshes. No first payment, protected contact or required retry changed. |
| [Billing and exits](out/holds.json) | Across 48 public entries, 24 holds suppress all further requests and actions. All 24 permitted continuations finish. Four in-flight billing checks release reservations and record one charge each. |
| [Preservation](out/UPWCGH.json) and [earlier recordings](out/history-UPWCGH.json) | The seven retained comparisons include 523 approval records, prior panel and interaction checks, offline histories, limits and traced execution. No protected action changed. In two successful ordinary traces the selected code made two more direct-result reads and one more simple-view read. The 16 post-attempt traces were unchanged. |
| [Static dependency inventory](out/dependencies.json) | Definitions, callers, field reads, writes and mutations are indexed against the disposable file. A static edge does not establish dynamic execution. Compare the two changed and two added methods with v8. The [originality](out/selected-originality.json) delta instead uses the original Hero reference. The [shared gate](out/selected-gate.json) scans a temporary build. |

The [ordinary review](receipt/README.md), [approval review](approval/README.md) and [separate independent evaluation](independent/README.md) report both gains and losses. The two correction records and the eleven-panel comparison connect the reviewers' original TPWCGH reports to the corrected file. The late check distinguishes the two hashes. Historical trial records for [TPWC](out/TPWC.json) and [TPWCR](out/TPWCR.json) retain failures outside the earlier preservation panels. No T variant is selected.

[The entry runner](discriminate.py) crosses ten response wordings, nine merchant outcomes and three budgets using a scripted customer and store. Refreshes are forced continuations after a real first response. For a wrong step the harness records the attempted next action and stops before answering it. [Late checks](late.py) likewise grade dispatch only. The observations measure instructions, messages, wire arguments, local request counts and finishing state. They give no evidence of real payment settlement. No live model or paid evaluation ran.

## Reproduction

Use CPython 3.12 with assertions enabled in the private repository. Scripts use the committed v8 source and disposable copies under `/tmp/oro-f4-v1/v9-plan`. [Verification](verify.py) reconstructs the trial and dependency index and cross-checks the frozen files, stored controls, negative results, report identities and counts. It does not execute the independent suites.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v9-plan
lab=/tmp/oro-f4-v1/v9-plan
python3 -IB "$z/v9_arms.py" UPWCGH
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/anatomy9.py" | cmp - "$z/out/dependencies.json"
python3 -IB "$z/discriminate.py" S E W C WC SEWC L A | cmp - "$z/out/probe.json"
python3 -IB "$z/discriminate.py" T P TPWC R TPWCR | cmp - "$z/out/follow.json"
python3 -IB "$z/discriminate.py" G H TPWCG TPWCH TPWCGH | cmp - "$z/out/trial.json"
python3 -IB "$z/discriminate.py" U UPWC UPWCGH | cmp - "$z/out/corrected.json"
python3 -IB "$z/late.py" TPWCGH U UPWC UPWCGH | cmp - "$z/out/late.json"
python3 -IB "$z/holds.py" | cmp - "$z/out/holds.json"
```

[Preservation](preserve9.py) uses the existing local recordings. Stop at changed requests. Rerun each test in a separate process. The comparison normalizes candidate identity, verifies actions and reports paired timing separately. Peer counts can change as other lines advance. [The scan](scan.py) requires both working files to still match v8. It directs the shared builder to a temporary path and verifies that the two working files are unchanged.

```bash
paid=../../local-runs/fork4-v2-2026-12-17/paid
for test in panels prefixes matrix interactions decisions limits trace
do
    python3 -IB "$z/preserve9.py" UPWCGH "$test" "$paid"
done
python3 -IB "$z/preserve9.py" UPWCGH history "$paid" | cmp - "$z/out/history-UPWCGH.json"
python3 -IB "$z/preserve9.py" UPWCGH collect
python3 -IB "$f/analysis/v1-build/originality.py" "$lab/UPWCGH.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/preserve9.py" UPWCGH static
python3 -IB "$z/scan.py" UPWCGH
cmp "$lab/UPWCGH-scan.json" "$z/out/selected-gate.json"
```

Independent definitions, input locks and per-episode traces remain outside Git. Their owners must rerun the protected panels against the actual source and distribution. Every inspected observation is now development evidence. Reserve new independent cases for the implementation hash. Discarding the disposable files leaves the frozen v8 build intact.
