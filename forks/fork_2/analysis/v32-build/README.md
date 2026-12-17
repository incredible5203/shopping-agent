# Reproducing the fork_2 v32 development build

December 17, 2026 · [Build record](../../build-log-agent-v32-Codex.md) · [Approved scope](../../update-plan-agent-v32-Codex-2026-12-17.md) · [Protocol](protocol-Codex.md) · [Audit](audit-Codex.json)

Use the checkout containing this build, CPython 3.12 with assertions enabled and the original Git commits. All store and model transports in these tests are local. Prior paid archives are needed for historical replay only. Never count the cases across different panels as independent tasks.

| Check | Evidence |
|---|---|
| Installed working and distributed bytes | [Builder output](build-Codex.json), [team scan](team-Codex.txt), [verified edit boundary](../v32-plan/structure-Codex.json) |
| Plain orders across a stock refusal, changed prices and automatic offers | [Stage protocol](stages-protocol-Codex.md), [runner](stages-Codex.py), [per-stage records](stages-Codex.json) |
| Literal text, later grants, replacement items, strict and inclusive comparison | [Payment report](intake-results-Codex.md), [196 paths](intake-Codex.json) |
| Successive selections with a changing fee | [Offer report](offer-results-Codex.md), [44 paths](offer-Codex.json) |
| Stock, cart writes, withdrawal and partial releases | [Stock report](stock-results-Codex.md), [182 paths](stock-Codex.json) |
| Did failure to recognize a cancellation explain six faulty paths? | [Probe design](cancellation-protocol-Codex.md), [state intervention records](cancellation-Codex.json), [interpretation](../../build-log-agent-v32-Codex.md#new-independent-stores) |
| Existing stores, full factorial trials and exact historical coverage | [Original reports and test descriptions](../v32-plan/README.md), [digests of the rerun](audit-Codex.json) |

## Check the committed results

From `private/oro` run these commands on the v32 checkout. The short audit checks the installed pair, frozen v30 file, Git v31 source, selected plan at `2d256ae45`, build checks and stored evidence. It does not execute the archived histories.

```bash
set -euo pipefail
F=forks/fork_2
A=$F/analysis
U=$A/v32-plan
B=$A/v32-build
D=$F/dist/agent.py
K=$(mktemp -d)
M=$K/pins.json
Z=$K/arms
python3 -IB "$B/audit-Codex.py" | cmp - "$B/audit-Codex.json"
python3 -IB "$U/sources-Codex.py" "$K/screen" --screen > "$K/screen.json"
python3 -IB "$U/sources-Codex.py" "$Z" > "$M"
cmp "$K/screen.json" "$U/screen-Codex.json"
cmp "$M" "$U/sources-Codex.json"
cmp "$Z/dtos.py" "$F/agent.py"
cmp "$Z/dtos.py" "$D"
cp "$D" "$Z/dtos.py"
```

The plan audit with `--current` ran on v31 during intake. Omit that flag on this checkout. The generated grid needs the name `dtos.py`. Copying the inspected distribution over that temporary file ensures the repeated tests consume the packaged bytes. The rejected first pass remains separate under `screen`.

## Run the independent stores

```bash
for n in intake offer cancellation
do
    python3 -IB "$B/$n-Codex.py" | cmp - "$B/$n-Codex.json"
done
python3 -IB "$B/stages-Codex.py" "$Z" | cmp - "$B/stages-Codex.json"
python3 -IB "$B/stock-Codex.py" --compare | cmp - "$B/stock-Codex.json"
```

The stock comparison rejects regressions against v31. Absolute safety fails on both versions. Run the following check separately. The expected failure prints the same observations and reports the unsafe paths. The six cancellation failures are a subset of the 50 unsafe paths.

```bash
python3 -IB "$B/stock-Codex.py" > "$K/strict.json"
```

## Reproduce the build and all prior checks

Continue in the shell from the first two sections. The builder rewrites the distribution. It does not freeze a version. The builder and team scan inspect other agents at the time of the run. Use the same comparison set for exact output comparison.

```bash
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$K/build.json"
cmp "$D" "$Z/dtos.py"
python3 -IB "$U/audit-Codex.py" | cmp - "$U/audit-Codex.json"
archive_for_version() {
    printf '%s' "../../local-runs/fork2-v$1-2026-12-17/paid"
}
N=$(archive_for_version 29)
arms=d,t,o,s,dt,do,ds,to,ts,os,dto,dts,dos,tos,dtos
python3 -IB "$U/context-Codex.py" "$K/screen" "$Z" > "$K/context.json"
python3 -IB "$U/intake-store-Codex.py" "$Z" > "$K/intake.json"
python3 -IB "$U/panels-Codex.py" "$Z" build > "$K/panels.json"
python3 -IB "$U/panels-Codex.py" "$Z" planning > "$K/prior.json"
for n in intake-entry structure interaction offer-store offer-entry offer-tight stock-joint basket-final
do
    python3 -IB "$U/$n-Codex.py" "$Z" > "$K/$n.json"
done
for n in offer-prior stock-check stock-stores basket-stores basket-check
do
    python3 -IB "$U/$n-Codex.py" > "$K/$n.json"
done
python3 -IB "$U/basket-limit-Codex.py" "$K/screen/dtos.py" > "$K/basket-limit.json"
for n in basket-history stock-history singles
do
    python3 -IB "$U/$n-Codex.py" "$N" > "$K/$n.json"
done
for n in history decisions
do
    python3 -IB "$U/$n-Codex.py" "$N" "$Z" > "$K/$n.json"
done
python3 -IB "$U/replay-Codex.py" "$Z" "$M" "$arms" 4 "$N" > "$K/grid.json"
python3 -IB "$U/replay-Codex.py" "$Z" "$M" dto,dtos 7 \
    "$(archive_for_version 27)" "$(archive_for_version 26)" \
    "$(archive_for_version 25)" "$(archive_for_version 24)" > "$K/past.json"
python3 -IB "$U/matrix-Codex.py" "$Z" "$(archive_for_version 26)" "$M" > "$K/matrix.json"
python3 -IB "$A/v29-review/compare-Codex.py" "$Z" "$M" > "$K/compare.json"
python3 -IB "$A/v29-plan/endpoints-Codex.py" "$Z" "$M" "base,$arms" > "$K/endpoints.json"
python3 -IB "$A/v29-plan/reserve-check-Codex.py" "$Z" "$M" "base,$arms" > "$K/reserve.json"
python3 -IB "$U/paired-Codex.py" "$Z/dtos.py" "$K/paired-dtos-work" "$(archive_for_version 25)" "$M" > "$K/paired-dtos.json"
python3 -IB "$A/v28-plan/gates-Codex.py" "$Z/dtos.py" "$K/gates-dtos-work" "$(archive_for_version 24)" > "$K/gates-dtos.json"
python3 -IB "$B/audit-Codex.py" "$K" | cmp - "$B/audit-Codex.json"
```

The full audit compares the 33 regenerated files to the committed plan digests, including both source manifests. The remaining plan record is the isolated builder. The installed builder has its own report and output path. The historical comparator stops on the first change in a request, action or observation. The audit preserves the eight incomplete earlier continuations, the known legacy failures and the unresolved payment and edit checks.
