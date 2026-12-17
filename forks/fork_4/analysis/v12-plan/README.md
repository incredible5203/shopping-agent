# Fork_4 v12 planning evidence

The [decision record](../../update-plan-agent-v12-2026-12-17.md) selects **PDHUBR** for an implementation review. [Frozen v11](../../agent_v11.json) stays in both working files. The [operator submission](../../../../notes/submissions/fork4-v11-ridge-hot2-2026-12-17/README.md) is a separate event on v11. The [generator](candidate12.py) reads Git objects and writes experimental agents only under `/tmp/oro-f4-v1/v12-plan`.

## Reading the evidence

| Question | Comparison and limitations |
|---|---|
| Which definitions and consumers move? | [Method and field index](out/dependencies.json). Two existing methods change and one is added. A static edge identifies potential coupling. Dynamic traces establish activity. |
| Can missing timestamps hide a settled payment? | [Approval review](approval/README.md). P and D remove 12 and 28 repeat transmissions on distinct challenge panels. Of the 168 additional boundary checks, 60 have only a matched prefix. |
| Can the same financial warning survive an unchanged basket edit? | [Transfer review](independent/README.md). H preserves 6,831 prior traces alone. Integration changes six old preservation labels. The original labels and the independent review are both retained. Forty repeats and six dangerous exits remain in the fresh 548. |
| Can payment, decline and a blanket stop be separated? | [Service review](receipt/README.md). U, B and R prevent 69 of 130 dangerous exits on the old panel. R is W in the standalone generator. The 140 single-intervention checks overlap the 516 new ones. |
| Are the arms independent where their rules meet? | [153 crossed decisions](out/overlap.json) cover every subset of P, D and H, the exit module and the final candidate. All 41 permitted probes survive. [406 earlier decisions](out/legacy.json) retain the original digest including twelve bad repeats. [Older timing, billing and dispatch checks](out/replay.json) use the original grading. |
| Does the protection apply to historical paid baskets? | [Receipt instrumentation](out/reach.json) shows no matching marker across 82 payment attempts. The [74 replay boundaries](out/history-PDHUBR.json) are fixed at the first changed or unavailable request. They describe older model output. |
| Can a different stock or price rule improve the recorded decisions safely? | [Supply](out/supply.json) tests 22 initialized contracts and a six-line recorded episode. [Substitutions](out/reversal.json) test 50 decisions, twelve new paired negative reviews and two recorded episodes. A stopped replay is never extended with the answers to the old requests. |
| What survived the integration? | [Retained controls](out/PDHUBR.json), [paired timing](out/timing.json), [shared gate](out/gate-PDHUBR.json), [static reach and peer review](out/originality-PDHUBR.json) and [checked report](out/verified.json). The verifier validates saved results and reconstructs source identities. Rerunning the experiments requires the separate commands below. |

The panels overlap. Counts are conditional on their own task, grading and replay mode. A proposed action, an actual transmission, a completed order and a credited result are separate observations. The independent panel inputs, drivers and individual histories remain private. Their reports contain aggregate outcomes and hashes. Inspected cases are development evidence for subsequent work.

## Reproduction

Use CPython 3.12 with assertions enabled in the private repository. The candidate hash is `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01`. The control is the [v11 build](../v11-build/README.md). T admits an exact repeated disclosure, M adds the currency comparison, and H validates the complete current order. S admitted untyped warnings. U narrows S. The independent folders document the additional negative controls. The experimental R name avoids a collision with the older trace suite's W label.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v12-plan
lab=/tmp/oro-f4-v1/v12-plan
arm=PDHUBR
python3 -IB "$z/candidate12.py" base P D PD T M H PDH U B R UBR "$arm"
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/anatomy12.py" | cmp - "$z/out/dependencies.json"
python3 -IB "$z/legacy.py" prior | cmp - "$z/out/legacy.json"
python3 -IB "$z/legacy.py" repeat | cmp - "$z/out/replay.json"
python3 -IB "$z/overlap.py" | cmp - "$z/out/overlap.json"
python3 -IB "$z/timing.py"
```

The next checks use local historical transcripts or the current peer inventory. The shared scan redirects the builder to a temporary file and requires both working files to match v11. Run each retained operation in its own process. Compare deterministic observations exactly and inspect measured timing independently. The current peer count may change.

```bash
paid=../../local-runs/fork4-v2-2026-12-17/paid
for probe in reach supply reversal
do
    python3 -IB "$z/$probe.py" "$paid" | cmp - "$z/out/$probe.json"
done
python3 -IB "$z/matrix12.py" "$arm"
for test in panels prefixes interactions decisions limits trace
do
    python3 -IB "$z/controls.py" "$arm" "$test" "$paid"
done
python3 -IB "$z/controls.py" "$arm" history "$paid" | cmp - "$z/out/history-$arm.json"
python3 -IB "$z/controls.py" "$arm" collect
python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/controls.py" "$arm" static
python3 -IB "$z/controls.py" "$arm" scan
cmp "$lab/$arm-scan.json" "$z/out/gate-$arm.json"
```

The original serial run for PDHUBR was interrupted after 36 variants. [The parallel run](matrix12.py) measures all 37 from scratch, matches each source digest and runs the existing grader. The equivalent serial command is `python3 -IB "$z/controls.py" "$arm" matrix`. The rejected PDM trial's supplemental 37-variant matrix stopped after 27 rows. No result or safety claim relies on that partial run. The two faults and changed unrelated states in the independent transfer tests already disqualify it. All acceptance tests apply to the exact final candidate.
