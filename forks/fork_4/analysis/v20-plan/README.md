# Reproduce the fork_4 v20 decision

[Decision, limitations and rollback](../../update-plan-agent-v20-2026-12-18.md) · [Verification record](out/verified.json) · [Frozen control](../../agent_v19.json)

The experiment uses the committed v19 bytes. [candidate20.py](candidate20.py) writes trials only under the temporary lab. [anatomy20.py](anatomy20.py) checks the selected SHA-256, definitions, callers and state access, including `self.env`. The selected arm is `ACMFDTXBR`. `ACMFDTXB` is the first combination. Its immediate results conceal 12 adverse attempts after re-editing.

| Trial keys | Change under study |
| --- | --- |
| A, C, M | Reject unsupported free delivery, contradictory color and incompatible material in the bounded display path. |
| F, D | Remember a standalone free-delivery requirement and recognize one or two decimal places in total limits. |
| T, X, B, R | Preserve a missing-step hold, invalidate a quote in a different recognized currency, bind an exact first delivery, retain an existing hold across exact refreshes. R reads the B stamp. |
| Q, H, W, Z | Veto any free-delivery requirement, react to a review keyword, treat any new suffix as currency, or overwrite the running dialogue list in the old color trial. Retained as failure demonstrations. |

[experiment.py](experiment.py) checks every original row, including arguments and intermediate state, against the physical v19 build. Each table includes all baseline rows. Overlay an arm's changed rows on the baseline to reconstruct the complete run. The digest covers that full mapping. The independent additions use the same runner, limits, scripted model and grades fixed before comparison. A changed state can leave the transmitted action unchanged. [differences20.py](differences20.py) identifies all changed actions among the older 406 and separately hashes the timed subset.

[refresh20.py](refresh20.py) injects one or two cart edits and stops at the attempted repeat. [overlap20.py](overlap20.py) records which hold existed before and after each edit. Its integer control changes only the supplied clock type. Its extension control instruments the state in memory. [provenance20.py](provenance20.py) separates a cached reply to an identical action from an invalid flag and retains the original color failure. [contact20.py](contact20.py) repeats missed earlier budgets and isolates a one-message trial. These experiments include adverse and ungraded cases.

## Instructions

Run in `private/oro` with assertions enabled. Use a single revision of each temporary trial during measurement. Timing values and today's peer inventory can change. Recorded histories stay local and stop at the first changed request. The public checkout used by the interface check was `6b63d706dbac84f74a270eea485ab93b7ec85afc`. No model service, wallet, network or live session is needed.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v20-plan
lab=/tmp/oro-f4-v1/v20-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/candidate20.py" base ACMFDTXB ACMFDTXBR
for name in shop shopextra
do
  python3 -IB "$z/experiment.py" "$name" base A C M F D ACM FD ACMFD Q TXBR ACMFDTXB ACMFDTXBR | cmp - "$z/out/$name.json"
done
for name in pay payextra
do
  python3 -IB "$z/experiment.py" "$name" base T X B TX TB XB TXB R BR TXBR H W ACMFD ACMFDTXB ACMFDTXBR | cmp - "$z/out/$name.json"
done
for name in anatomy20 scope20 differences20 overlap20 refresh20 contact20 provenance20
do
  python3 -IB "$z/$name.py" | cmp - "$z/out/$name.json"
done
for name in paths20 reach20
do
  python3 -IB "$z/$name.py" "$recordings" | cmp - "$z/out/$name.json"
done
for name in catalog19 chain19 delivery19 eight19 receipt19
do
  python3 -IB "$z/carry20.py" "$name" | cmp - "$z/out/$name.json"
done
for name in answers16 displays16 variation claims18 shipping18 terms18 notice18
do
  python3 -IB "$z/compare20.py" "$name" | cmp - "$z/out/$name.json"
done
for name in shopper closing
do
  python3 -IB "$z/revisit20.py" "$name" | cmp - "$z/out/$name.json"
done
for name in inventory endings dialogue groups17 width17 shop17 customer17 sequence17 follow17
do
  python3 -IB "$z/repeat20.py" "$name" | cmp - "$z/out/$name.json"
done
for name in entry16 choice16 stock16
do
  python3 -IB "$z/adjacent20.py" "$name" "$recordings" | cmp - "$z/out/$name.json"
done
for name in payment choices shortages challenge
do
  python3 -IB "$z/kept20.py" "$name" | cmp - "$z/out/$name.json"
done
for name in prior intersections interface replay reversal authority
do
  python3 -IB "$z/recheck20.py" "$name" "$recordings" | cmp - "$z/out/$name.json"
done
python3 -IB "$z/recheck20.py" timing "$recordings"
for arm in ACMFDTXB ACMFDTXBR
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls20.py" "$arm" static
  python3 -IB "$z/controls20.py" "$arm" scan "$recordings"
  python3 -IB "$z/controls20.py" "$arm" history "$recordings" | cmp - "$z/out/history-$arm.json"
  for name in panels prefixes matrix interactions decisions limits trace collect
  do
    python3 -IB "$z/controls20.py" "$arm" "$name" "$recordings"
  done
done
```

[verify.py](verify.py) checks the pin, action-level differences, positive controls, static results and SHA-256 of local scripts and evidence when compared with the committed output. It does not replace rerunning the actual build. Use fresh independent cases for a future build. The current fixtures are development data. Keep temporary agents and raw historical records out of Git.
