# Reproduce the isolated v13 checkout

[Build decision](../../build-log-agent-v13.md) · [Plan](../../update-plan-agent-v13-2026-12-16.md) · [Summary](out/summary.json) · [Public adjudication](independent/legacy.md) · [Veto evidence](audit/summary.json)

Run from `private/oro` using Python 3.12 with assertions enabled. Keep the two previous isolated inputs. Use an empty scratch directory for generated files. The builder opens its output exclusively and never updates the working agent or the distribution in the fork. The target digest is `2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc`.

## Build and verify bytes

```bash
A=forks/fork_3/analysis/v13-build
B=forks/fork_3/analysis/v11-build
H=forks/fork_3/analysis/v12-build
P=../../local-runs/anthony-2026-12-16/f3v10/checkout/agent.py
K=../../local-runs/fork3-v12-2026-12-16/checkout/agent.py
U=../../local-runs/fork3-v13-2026-12-16/checkout
Y=$(mktemp -d)
N="$Y/base/agent.py"
I="$Y/prefix/agent.py"
C="$Y/pin/agent.py"
python3 -IB "$A/build.py" "$K" "$N" --stage neutral
python3 -IB "$A/build.py" "$K" "$I" --stage ABC --checkpoint "$N"
python3 -IB "$A/build.py" "$K" "$C" --checkpoint "$N" > "$Y/pin.log"
for i in 1 2
do
    python3 -IB "$A/build.py" "$K" "$Y/from-parent-$i/agent.py" > "$Y/from-parent-$i.log"
    cmp "$Y/from-parent-$i.log" "$A/out/build.txt"
    cmp "$Y/from-parent-$i/agent.py" "$C"
done
cmp "$C" "$U/agent.py"
cmp "$C" "$U/dist/agent.py"
sha256sum "$C"
```

[The builder](build.py) checks the v12 and neutral digests. It compiles each stage and checks the UTF-8 byte limit. [Space recovery](space.py) removes fixed branches, merges identical setup work and caches normalized keys inside the two label lookups. The first neutral trial retained two normalized functions that also appeared in the current team distribution. The revised lookups avoid repeated normalization. The final [attribution](out/inheritance.txt) and [working comparisons](out/extra.json) have no remaining private overlap. The original team result stays visible.

## Technical and public comparisons

```bash
python3 -IB "$B/compare.py" "$N" "$C" "$I"
python3 -IB "$B/public_checks.py" "$N" "$Y/base/public" --jobs 3 > "$Y/base/public.log"
python3 -IB "$A/local.py" "$P" "$K" "$N" "$C"
python3 -IB "$A/parity.py" "$K" "$N" "$C" > "$Y/pin/parity.json"
python3 -IB "$A/entries.py" "$N" "$C" > "$Y/pin/entries.json"
python3 -IB "$A/paired.py" "$N" "$C" "$Y/arms" > "$Y/paired.json"
python3 -IB "$A/duties.py" "$C" > "$Y/pin/duties.json"
```

The v11 public wrapper can exit 1 on the unchanged neutral reference because it compares exact older expectations. Inspect its `public.json`. The [local runner](local.py) records nonzero old-reader exits without converting them to passes. [The final report](report.py) checks their actual identities, differences and evidence. [The two-client check](parity.py) compares independent mutable state, active long strings and normalized lookup priorities. [Runtime entry coverage](out/entries.json) concerns changed module functions and methods relative to neutral. It does not imply full branch coverage.

[Paired comparisons](out/paired.json) reuse ordinary mock stores only. They compare A, B, C and E alone, split the evidence, identity and held-item edits within B, build cumulative stages and omit one change at a time. In the D trial without B's behavior, D retains the product helper definitions it requires. Comparison panels overlap. The source files in `arms` are development trials. Do not select one as a distribution. The [rejected approval shortcut](duties.py) changes a temporary source and varies the visible stock answer. It is absent from both delivered copies.

See the [independent readers](independent/README.md) for reproduction of the three post-build panels. The [additional historical observer](independent/legacy_probes.py) accepts the v12 and v13 source paths as its two arguments. It records forced-ending assertions one trial at a time. It does not replace the original suite result.

## Historical and independent results

The following local readers require access to the existing, pinned historical archive. They use recorded model answers only when requests match. Run the sections independently so that a reported legacy failure cannot be confused with a successful full suite.

```bash
python3 -IB "$H/history.py" "$N" archived replay suite --jobs 4
python3 -IB "$H/history.py" "$C" archived audit trace --jobs 3
python3 -IB "$H/history.py" "$C" replay --jobs 5
python3 -IB "$H/history.py" "$C" suite --jobs 5
```

The last command exits nonzero on this candidate. Five readers assert a terminal result despite open requests. [The partial-output reader](suite.py) verifies the source digest and each recorded program output before applying the original checks to what exists. It retains `complete=false`. Run the following separately after that attempt.

```bash
python3 -IB "$A/suite.py" "$C" > "$Y/pin/partial.json"
python3 -IB "$A/report.py" "$Y" "$U" > "$Y/summary.json"
cmp "$A/out/summary.json" "$Y/summary.json"
```

The [D20 reader and instructions](audit/README.md) describe the separate four-arm observer. [D43](out/interfaces.json) uses the authorized operator's aggregate output. The report checks all three source pins, the comparison driver, control reproduction and aggregate paired counters. It accepts no private input data from that evaluation. The receipt of the approved aggregate, the earlier evidence files and unchanged team inputs are dependencies for exact reproduction. No live evaluation or submission is part of these commands.
