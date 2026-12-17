# Reproduce the checkout authority investigation

December 17, 2026 · [Analysis, diagram and decision](../../review-agent-v28-authority-Codex-2026-12-17.md) · [Protocol](protocol-Codex.md) · [Audited counts](audit-Codex.json)

Run with CPython 3.12 from `private/oro`. Use a fresh temporary directory. The working v28 is reconstructed from `1573798d7` and the earlier `scr` experiment from [the previous transformations](../v28-followup/source-Codex.py). Frozen v27 is checked against its original digest. The scripts use local simulated stores, local model responses or prior private traces. They require no account or API credentials.

| Names | What they measure |
|---|---|
| `base`, `scr` | Working v28 and the earlier proposal |
| `n`, `w`, `f` | An immediate negative, a wider question check, and that question check with a durable transition from waiting to holding |
| `nw`, `nf` | Equal-size comparisons. Only the latter preserves the new refusal through a later property acknowledgement. |
| `o`, `d`, `a`, `k` | [Initial clauses](original-notes-Codex.md), [dialogue](dialogue-notes-Codex.md), [amounts](amount-method-Codex.md) and allowing original action restrictions to coexist with a numerical clause |
| `odank` | All four larger interventions plus the immediate negative. An oversize diagnostic. The separate extended amount-lifetime study runs independently. |

## Source and public synthetic checks

```bash
set -eu
Y=forks/fork_2/analysis/v28-authority
P=$Y/../v28-plan
T=$(mktemp -d)
A=$T/arms
python3 -IB "$Y/trial-Codex.py" "$A" n,w,nw,f,nf,o,d,a,od,oa,da,oda,odan,k,ak,odank > "$T/trial.json"
cmp "$T/trial.json" "$Y/trial-Codex.json"
for k in flow live-path question audit; do
  python3 -IB "$Y/$k-Codex.py" "$A" > "$T/$k.json"
  cmp "$T/$k.json" "$Y/$k-Codex.json"
done
for k in dialogue-study amount-study amount-ownership; do
  python3 -IB "$Y/$k-Codex.py" "$A/scr.py" > "$T/$k.json"
  cmp "$T/$k.json" "$Y/$k-Codex.json"
done
for k in original-study original-interaction; do
  python3 -IB "$Y/$k-Codex.py" > "$T/$k.json"
  cmp "$T/$k.json" "$Y/$k-Codex.json"
done
python3 -IB "$Y/timing-Codex.py" "$A" > "$T/timing.json"
```

[Flow records](flow-Codex.json) index `legend` by arm, suite and task. Each record is a pair of the invocation sequence and normalized store actions. `0` and `1` denote one and two products. Direct and automatic completion are separate store runs. The observer retains all incorrect payments plus a one-item direct example of every other script. `approval` injects only the missing approval duty. `withhold` replaces a successful last check with a veto on the observed subset. It does not alter earlier calls. [Full interviews](live-path-Codex.json) allow the agent to choose its own question. [The question study](question-Codex.json) includes a controlled change to a catalog field. The model remains scripted.

The [audit](audit-Codex.py) checks the stored artifacts against the reconstructed sources. The other runners regenerate the measurements. [Timing samples](timing-Codex.json) are machine dependent. Compare the action assertions separately from elapsed CPU time.

## Additional checks with local private archives

```bash
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D27=../../local-runs/fork2-v27-2026-12-17/paid
python3 -IB "$Y/interactions-Codex.py" "$A" "$D26" "$T/trial.json" > "$T/interactions.json"
cmp "$T/interactions.json" "$Y/interactions-Codex.json"
python3 -IB "$Y/paired-Codex.py" "$A" "$D25" "$T/paired" "$T/trial.json" > "$T/paired.json"
cmp "$T/paired.json" "$Y/paired-Codex.json"
for arm in nw nf; do
  python3 -IB "$P/gates-Codex.py" "$A/$arm.py" "$T/$arm-checks" "$D24" > "$T/$arm-gates.json"
  python3 -IB "$P/replay-Codex.py" "$A" "scr,$arm" 5 "$D27" "$D26" "$D25" "$D24" > "$T/$arm-replay.json"
done
```

The [interaction report](interactions-Codex.json) indexes before and after results in `traces`. The 698 prior probes include 622 older branches and 76 exposure controls. The 13 fixed comparisons cover independent duties, known recovery and other agent features. In the [paired comparison](paired-Codex.json), the wrapper passes the new input hash in memory to the existing runner. The historical assertions and the five separately checked differences stay intact.

Compare [nf checks](gates-Codex.json) with [nw checks](nw-gates-Codex.json) and [nf replay](replay-Codex.json) with [nw replay](nw-replay-Codex.json). Replay stops reuse at the first mismatch. Timing, worker order and the team comparison corpus can vary. The [prior scheduling study](../v28-followup/schedule-Codex.json) gives an independent way to check a startup ordering difference.
