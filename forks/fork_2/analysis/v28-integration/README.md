# Reproducing the two reductions and checkout integration

December 17, 2026 · [Protocol](protocol-Codex.md) · [Decision record](../../build-log-agent-v28-integration-Codex.md) · [Source hashes](source-Codex.json)

Use CPython 3.12.15 from `private/oro` with assertions enabled. Keep the work directory outside the fork. The generator reads the original v28 development source and distribution from commit `1573798d7` and checks the frozen v27 file. It rebuilds the exact [oversize checkout experiment](../v28-authority/trial-Codex.json). No call requires network credentials.

| File in scratch | Meaning |
|---|---|
| `base.py` | Original working v28 |
| `lean.py` | Common size savings only |
| `odank.py` | Original expanded experiment, including the earlier grouped defaults |
| `compact.py` | Expanded experiment with three local changes to the checkout implementation |
| `combined.py` | Both reductions and the expanded behavior |

## Source and independent checks

```bash
set -eu
F=forks/fork_2
I=$F/analysis/v28-integration
P=$F/analysis/v28-plan
T=$(mktemp -d)
A=$T/sources
python3 -IB "$I/source-Codex.py" "$A" > "$T/source.json"
cmp "$T/source.json" "$I/source-Codex.json"
python3 -IB "$I/base-literals-Codex.py" "$A/base.py" "$A/odank.py" > "$T/base-literals.json"
python3 -IB "$I/compact-authority-check-Codex.py" "$A/odank.py" "$A/compact.py" > "$T/compact-authority-check.json"
python3 -IB "$I/independent-Codex.py" "$A"/{base,lean,odank,compact}.py > "$T/independent-reductions.json"
python3 -IB "$I/independent-Codex.py" "$A"/{base,lean,odank,compact,combined}.py > "$T/independent.json"
for k in rejected endpoints routes runtime; do
  python3 -IB "$I/$k-Codex.py" "$A" > "$T/$k.json"
done
for k in base-literals compact-authority-check independent-reductions independent rejected endpoints routes; do
  cmp "$T/$k.json" "$I/$k-Codex.json"
done
```

[Literal checks](base-literals-notes-Codex.md) include type-sensitive changes. [Independent verification](independent-notes-Codex.md) describes the two groups of equal executables and the deliberate faults. [Rejected reflow](rejected-Codex.json) reproduces the first failed comparison. [Checkout reduction](compact-authority-notes-Codex.md) covers the three altered methods. [Endpoint comparisons](endpoints-Codex.json) also compare the new behavior with the original v28 agent. [Call counts](routes-Codex.json) and [time samples](runtime-Codex.json) use the same local batches. CPU timings depend on the machine.

## Checks that need the archived local trials

```bash
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D27=../../local-runs/fork2-v27-2026-12-17/paid
for k in lean combined; do
  python3 -IB "$P/gates-Codex.py" "$A/$k.py" "$T/$k-checks" "$D24" > "$T/$k-gates.json"
done
python3 -IB "$I/interactions-Codex.py" "$A" "$D26" "$T/source.json" > "$T/interactions.json"
python3 -IB "$I/paired-Codex.py" "$A/combined.py" "$D25" "$T/paired" > "$T/paired.json"
python3 -IB "$P/replay-Codex.py" "$A" base,lean,odank,compact,combined 5 "$D27" "$D26" "$D25" "$D24" > "$T/replay.json"
for k in interactions paired replay lean-gates combined-gates; do
  cmp "$T/$k.json" "$I/$k-Codex.json"
done
```

The [two reduced](lean-gates-Codex.json) [build reports](combined-gates-Codex.json) include the team comparison. Changes to the public corpus can change its counts. [Interactions](interactions-Codex.json) compare complete results before summarizing. The [paired runner](paired-Codex.py) supplies only the candidate identity to a private instance of the previous runner. Its historical expectations remain in force. [Replay](replay-Codex.json) stops at the first changed request, tool action, observation or shopper state. A worker scheduling difference must be investigated before a repeat is accepted.

## Audit and ordinary build

The audit reads the archived JSON reports alongside freshly generated source files. Use `staged` only while both active files are the original v28. Once the verified bytes are installed, use `installed`. The final commands rewrite the distribution from the working source.

```bash
cmp "$F/agent.py" "$A/combined.py"
cmp "$F/dist/agent.py" "$A/combined.py"
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$T/build.json"
cmp "$F/dist/agent.py" "$A/combined.py"
python3 -IB "$I/audit-Codex.py" "$A" installed > "$T/audit.json"
cmp "$T/audit.json" "$I/audit-Codex.json"
```

The [build report](build-Codex.json) and [installed audit](audit-Codex.json) describe a development build. The checkout failures in the [decision record](../../build-log-agent-v28-integration-Codex.md) remain release blockers.
