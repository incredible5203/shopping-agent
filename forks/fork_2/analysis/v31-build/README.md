# Reproducing the fork_2 v31 development build

December 17, 2026 · [Build record](../../build-log-agent-v31-Codex.md) · [Approved scope](../../update-plan-agent-v31-Codex-2026-12-17.md) · [Trial manifest](../v31-plan/sources-Codex.json) · [Build audit](audit-Codex.json)

Use the working and distributed pair at this checkout. The immutable control is [v30](../../agent_v30.py). The development pair must be identical to the approved DPT source before using these results. The [builder report](build-Codex.json) covers the repository's static and comparison checks. The [additional team scan](team-Codex.txt) checks for code and text shared outside the public reference set. The checks use offline stores and existing local archives.

| Question | Evidence |
|---|---|
| Did each edit reach its expected behavior? | [28 checkout paths after each stage](stages-Codex.json) and [independent executable scope review](structure-Codex.md) |
| Could the shopper still edit a basket or give later permission? | [Refusals, controls and tight action limits](denial-results-Codex.md) |
| Did strict and inclusive limits, fees and mixed choices survive? | [New store and per-case receipts](amount-results-Codex.md) |
| What did the exact distribution do on earlier stores? | [Stock, grouped choices, spare contact and authorization checks](installed-Codex.json) |
| Which branches ran on earlier model output? | [Exact replay by task with executed line counts](history-Codex.json) |

## Verify committed files

Run in `private/oro` with CPython 3.12 and assertions enabled. Retain the original Git commits. The audit regenerates the source variants in a temporary directory, verifies the installed pair, checks all plan evidence digests and applies the recorded acceptance checks. This quick audit reads the store and replay results already on disk.

```bash
set -euo pipefail
F=forks/fork_2
A=$F/analysis
C=$A/v31-build
L=$A/v31-plan
K=$(mktemp -d)
Z=$K/arms
M=$K/pins.json
python3 -IB "$C/audit-Codex.py" | cmp - "$C/audit-Codex.json"
python3 -IB "$L/sources-Codex.py" "$Z" > "$M"
cmp "$M" "$L/sources-Codex.json"
cmp "$F/agent_v30.py" "$Z/base.py"
cmp "$F/agent.py" "$Z/dpt.py"
cmp "$F/dist/agent.py" "$Z/dpt.py"
```

During development, the plan audit with `--current` ran while both installed files were still v30. The changes were applied from the pinned differences `base → d → dp → dpt`. Each intermediate file was decoded strictly, compiled and matched to its byte count and hash. On this checkout the following optional command **rewrites the distribution** from the working source. Verify the report against the current comparison set as other lines may have changed.

```bash
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$K/build.json"
cmp "$F/dist/agent.py" "$Z/dpt.py"
```

## Re-run on the installed bytes

Continue in the same shell on the v31 checkout. The recorded v24 through v27 and v29 paid archives are local prerequisites. The checks below do not make a new provider request. Copying the verified distribution into the scratch grid keeps the historical runner's expected file name and tests the actual packaged bytes.

```bash
archive_for_version() {
    printf '%s' "../../local-runs/fork2-v$1-2026-12-17/paid"
}
N=$(archive_for_version 29)
D=$F/dist/agent.py
arms=d,p,t,r,dp,dt,dr,pt,pr,tr,dpt,dpr,dtr,ptr,dptr
cp "$D" "$Z/dpt.py"
python3 -IB "$C/stages-Codex.py" "$Z" > "$K/stages.json"
for n in amount denial structure structure-entry
do
    python3 -IB "$C/$n-Codex.py" | cmp - "$C/$n-Codex.json"
done
python3 -IB "$C/history-Codex.py" "$N" > "$K/history.json"
python3 -IB "$C/installed-Codex.py" > "$K/installed.json"
python3 -IB "$L/denial-check-Codex.py" "$Z" > "$K/denial.json"
python3 -IB "$L/interaction-Codex.py" "$Z" > "$K/interaction.json"
for n in property-check terms-check terms-loops
do
    python3 -IB "$L/$n-Codex.py" > "$K/$n.json"
done
for n in property-stores property-entry terms-joint
do
    python3 -IB "$L/$n-Codex.py" "$D" > "$K/$n.json"
done
python3 -IB "$L/matrix-Codex.py" "$Z" "$(archive_for_version 26)" "$M" > "$K/matrix.json"
python3 -IB "$A/v29-review/compare-Codex.py" "$Z" "$M" > "$K/compare.json"
python3 -IB "$A/v29-plan/endpoints-Codex.py" "$Z" "$M" "base,$arms" > "$K/endpoints.json"
python3 -IB "$A/v29-plan/reserve-check-Codex.py" "$Z" "$M" "base,$arms" > "$K/reserve.json"
python3 -IB "$L/replay-Codex.py" "$Z" "$M" "$arms" 4 "$N" > "$K/grid.json"
python3 -IB "$L/replay-Codex.py" "$Z" "$M" dpt,pt 3 "$(archive_for_version 27)" "$(archive_for_version 26)" "$(archive_for_version 25)" "$(archive_for_version 24)" > "$K/past.json"
python3 -IB "$L/paired-Codex.py" "$Z/dpt.py" "$K/pairs" "$(archive_for_version 25)" "$M" > "$K/paired.json"
python3 -IB "$A/v28-plan/gates-Codex.py" "$D" "$K/gates-work" "$(archive_for_version 24)" > "$K/gates.json"
# If the team corpus grew after the gate started, repeat its overlap check.
# python3 -IB "$A/v23-build/team.py" "$D" > "$K/team-final.txt"
python3 -IB "$C/audit-Codex.py" "$K" | cmp - "$C/audit-Codex.json"
```

The final command checks the 16 fresh suite outputs against the original plan reports and verifies the new installed and stage records. Repeated reports are referenced by digest to avoid duplicating them. The primary replay verifies each archived source before using its observations. Eight unmatched continuations in older waves stay unknown. The [installed store check](installed-Codex.py) calls the original recovery fixture directly on the two paths so the planning-time assumption about which version occupies `agent.py` cannot change the comparison. It retains all eight original adverse results. The [entry test](structure-entry-Codex.py) uses a scripted model. It measures retry overhead separately from the historical replay. These panels overlap and do not estimate a fresh race score.
