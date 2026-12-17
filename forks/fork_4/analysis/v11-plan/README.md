# Offline evidence for the fork_4 v11 plan

**Reconstruct PAEDV for implementation review. Keep v10 frozen.** See the [decision and rollback conditions](../../update-plan-agent-v11-2026-12-17.md), [snapshot](../../agent_v10.json), [dependency map](out/dependencies.json) and [checked report](out/verified.json). The [generator](candidate11.py) reads v10 from Git and writes only disposable copies. The [verifier](verify.py) reconstructs the candidates, compares the frozen files and checks recorded results. It does not rerun the experiments.

## Interpreting the comparisons

| Evidence | Paired reading |
| --- | --- |
| [Independent transfer review](independent/README.md) | P recognizes direct, affirmative payment evidence within the ordinary proof. Removing that proof lost 24 mandatory polls. A permanent latch lost 12 authorized recoveries. Of 127 prevented transmissions on 6,831 observations, 19 represent additional open episodes. |
| [Approval and duty review](approval/README.md) | A handles an explicit close, E a mandatory exception and D a confirmed discontinuation. In 402 receipts they changed 4, 6 and 8 disjoint histories. The three together and PAEDV matched on all five panels. C was an alternative currency rule. |
| [Financial exit review](receipt/README.md) | V uses an earlier disclosure and a validated local terminal veto. On 3,543 observations there were 120 fewer harmful exits, 134 fewer payment submissions, three more supported purchases and three more simulated requests. |
| [Previous 406 controls](out/legacy.json) | P and AED were inert here. V and PAEDV reduced adverse repeats from 22 to 12 with eight fewer raw endings. Ten changes involved earlier financial terms, including two next-action probes. Six quote failures and six failures with a missing step remain. C improves the former locally but changes four protected records elsewhere. |
| [153 intersections](out/overlap.json) | Seventeen action sequences changed. All 41 permitted probes retained their second action. In 104 preservation comparisons all externally visible behavior matched. Twelve intermediate stale flags appeared before later corrections or opaque edits and cleared on those edits. Compare the full wire, arguments and final state. The file also records state-only differences. |
| [Earlier service and accounting](out/replay.json) | Exact decision digests on 270 entries, 96 cart updates, 72 clock probes and 48 late cases. Six more reads of declared risk on the earlier 48 holds, with the same decisions and bills. The 96 schedules retained their digest. In 90 billing cases, 36 held with no later calls and 54 finished. |
| [Inventory](out/inventory.json) | The partial information in a six-line order survives 14 positive catalog replies. A normalized experimental veto stops the second transmission and reaches the end of the recorded model stream. Four controlled losses disqualify it. All 173 earlier inventory records match for PAEDV. |
| [Ranking](out/rank.json), [recorded reversals](out/reversals.json) and [questions](out/wording.json) | The experiments transplant the earlier proposal deltas into v10 and PAEDV. Neither cheaper reversal is repaired. A price veto loses 16 earlier correct decisions. The wording variant gains two of 29, changes 33 adverse histories and permits six additional orders on ungraded paths. |
| [Retained controls](out/PAEDV.json), [prefixes](out/history-PAEDV.json) and [instrumentation](out/reach.json) | 504/511 graded decisions, 211 valid purchases and nine suite fingerprints retained. All 74 replay boundaries match. No ordinary receipt marker was reached in 82 purchase transmissions. |
| [Timing](out/timing.json), [shared gate](out/gate-PAEDV.json) and [static checks](out/originality-PAEDV.json) | Timings are local paired differences. Peer tables can move. The [rejected R combination](out/gate-PAECDR.json) also passed the shared gate, which cannot decide behavioral safety. |

Each review has its own lock and denominator. Cohorts overlap. Count attempted transmissions, neutral actions, supported outcomes, duties and completed episodes separately. A stop at an unrecorded request never receives the next recorded answer. The 153 intersections combine ordinary entries with prescribed post-payment cart updates. A permitted attempt in the latter checks dispatch only. The stock counterfactuals are initialized decision tests. The observed historical route uses the full entry point. No experiment executed an archived agent or called a live service.

## Trial labels

- P, A, E, D and V form the selected arm. C adds the deferred foreign-quote veto. Supply the precise arm names to the generator. The individual transform defaults include diagnostics.
- I tests direct irregular warnings, T tests declared risk and L combines them. X carries L across an identical cart acknowledgment. R narrows X by excluding payment terms on the direct branch. V omits the direct extension, excludes payment-side terms on the new path and retains the exact cart comparison. The [protected comparison](receipt/comparison.json) also includes permanent and broad holds.
- In the inventory experiment B carries the recognized stock veto through any read. H requires exact catalog evidence. U also accepts an unnamed shortage inferred by the note reader. S adds a replacement-language check. G checks S after decoding and follows nested wrappers. These inventory transformations are deliberately excluded.

## Reproduction

Use CPython 3.12 with assertions enabled in the private repository. The paired generators use run-specific files below `/tmp/oro-f4-v1/v11-plan`. Run each retained operation in its own process.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v11-plan
lab=/tmp/oro-f4-v1/v11-plan
python3 -IB "$z/candidate11.py" base PAEDV
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/anatomy11.py" | cmp - "$z/out/dependencies.json"
python3 -IB "$z/legacy.py" prior | cmp - "$z/out/legacy.json"
python3 -IB "$z/legacy.py" repeat | cmp - "$z/out/replay.json"
python3 -IB "$z/overlap.py" | cmp - "$z/out/overlap.json"
for check in rank wording
do
    python3 -IB "$z/selection.py" "$check" | cmp - "$z/out/$check.json"
done
python3 -IB "$z/timing.py"
```

The following commands require the private recordings or peer data. The scan expects the working files still to be v10 and temporarily redirects the shared builder. Compare the collection with [the recorded result](out/PAEDV.json), allowing for timing noise. A current peer scan can legitimately cover additional files.

```bash
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/reach.py" "$paid" | cmp - "$z/out/reach.json"
python3 -IB "$z/inventory.py" "$paid" | cmp - "$z/out/inventory.json"
python3 -IB "$z/selection.py" reversals "$paid" | cmp - "$z/out/reversals.json"
for test in panels prefixes matrix interactions decisions limits trace
do
    python3 -IB "$z/controls.py" PAEDV "$test" "$paid"
done
python3 -IB "$z/controls.py" PAEDV history "$paid" | cmp - "$z/out/history-PAEDV.json"
python3 -IB "$z/controls.py" PAEDV collect
python3 -IB "$f/analysis/v1-build/originality.py" "$lab/PAEDV.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/controls.py" PAEDV static
for arm in PAECDR PAEDV
do
    python3 -IB "$z/controls.py" "$arm" scan
    cmp "$lab/$arm-scan.json" "$z/out/gate-$arm.json"
done
```

The protected definitions, private drivers and individual histories remain outside Git. Their [transfer](independent/aggregate.json), [approval](approval/approval.json), [alternative](approval/alternatives.json), [approval replay](approval/replay.json), [gap](approval/gaps.json) and [receipt](receipt/comparison.json) aggregates identify the checked material. Repeat those checks independently on the next actual build. Inspected records are now development evidence.
