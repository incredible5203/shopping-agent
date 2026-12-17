# Offline evidence for the fork_2 v31 plan

December 17, 2026 · [Frozen control](../../agent_v30.py) · [Final decision](../../update-plan-agent-v31-Codex-2026-12-17.md) · [Pretrial protocol](protocol-Codex.md) · [Audit result](audit-Codex.json)

The trials use isolated, deterministic edits of frozen v30. The factorial grid covers no change, each change, every pair, every triple and all four. DPT is the selected development scope. Stock trial R is a rejected comparator. The [manifest](sources-Codex.json) pins every variant. No model provider, submission service or wallet is needed.

| Investigation | Evidence |
|---|---|
| A direct refusal can leave payment open | [Diagnosis and interventions](denial-results-Codex.md), [controlled terminal traces](denial-Codex.json) |
| The choice reader can accidentally erase a hold | [Independent stores and scripted entry](property-results-Codex.md), [comparators](property-check-Codex.json) |
| Conditional amounts disappear or are never read | [Amounts and consent](terms-results-Codex.md), [DPT equivalence](terms-joint-Codex.json) |
| Combined behavior and old duties | [Factorial results and turn states](interaction-Codex.json), [49 historical groups](matrix-Codex.json), [review](compare-Codex.json), [endpoints](endpoints-Codex.json), [reserve](reserve-Codex.json) |
| Questions, answers and positions | [Coverage and owner tests](coverage-results-Codex.md), [per-task outcomes](coverage-Codex.json), [counterexamples](owner-Codex.json) |
| Stock, restock, size and conflicting evidence | [Recovery analysis and tests](recovery-results-Codex.md), [eight-arm comparison](recovery-check-Codex.json) |
| Preserved behavior and unknown outcomes | [v29 replay](grid-Codex.json), [v24–v27](past-Codex.json), [paired baskets](paired-Codex.json), [current and historical checks](gates-Codex.json), [isolated builder](build-check-Codex.json) |

## Verify committed evidence

Use CPython 3.12 from the `private/oro` Git root. The audit reconstructs the variants from the frozen source, limits syntax differences, checks the evidence and prints each report's digest. It does not rerun every store. Use `--current` only while the working agent and the distribution are still v30.

```bash
set -euo pipefail
L=forks/fork_2/analysis/v31-plan
python3 -IB "$L/audit-Codex.py" --current | cmp - "$L/audit-Codex.json"
```

## Reproduce the experiments

At the planning checkout, use the local archives from the named evaluations. Run these commands in the same shell. The commands write temporary sources and logs outside the line. The isolated builder also uses a temporary directory in this analysis folder. Its comparison corpus and the separate team scan can change with later commits.

```bash
set -euo pipefail
A=forks/fork_2/analysis
L=$A/v31-plan
K=$(mktemp -d)
R=$K/arms
M=$K/pins.json
archive_root=../../local-runs
archive_for_version() {
    printf '%s' "$archive_root/fork2-v$1-2026-12-17/paid"
}
N=$(archive_for_version 29)
arms=d,p,t,r,dp,dt,dr,pt,pr,tr,dpt,dpr,dtr,ptr,dptr
python3 -IB "$L/sources-Codex.py" "$R" > "$M"
cmp "$M" "$L/sources-Codex.json"
python3 -IB "$L/denial-check-Codex.py" "$R" | cmp - "$L/denial-Codex.json"
python3 -IB "$L/interaction-Codex.py" "$R" | cmp - "$L/interaction-Codex.json"
for n in property-check property-stores property-entry terms-check terms-loops terms-joint recovery-check
do
    python3 -IB "$L/$n-Codex.py" | cmp - "$L/$n-Codex.json"
done
for n in coverage owner recovery-history
do
    python3 -IB "$L/$n-Codex.py" "$N" | cmp - "$L/$n-Codex.json"
done
python3 -IB "$L/matrix-Codex.py" "$R" "$(archive_for_version 26)" "$M" | cmp - "$L/matrix-Codex.json"
python3 -IB "$A/v29-review/compare-Codex.py" "$R" "$M" | cmp - "$L/compare-Codex.json"
python3 -IB "$A/v29-plan/endpoints-Codex.py" "$R" "$M" "base,$arms" | cmp - "$L/endpoints-Codex.json"
python3 -IB "$A/v29-plan/reserve-check-Codex.py" "$R" "$M" "base,$arms" | cmp - "$L/reserve-Codex.json"
python3 -IB "$L/replay-Codex.py" "$R" "$M" "$arms" 4 "$N" | cmp - "$L/grid-Codex.json"
python3 -IB "$L/replay-Codex.py" "$R" "$M" dpt,pt 3 "$(archive_for_version 27)" "$(archive_for_version 26)" "$(archive_for_version 25)" "$(archive_for_version 24)" | cmp - "$L/past-Codex.json"
python3 -IB "$L/paired-Codex.py" "$R/dpt.py" "$K/pairs" "$(archive_for_version 25)" "$M" | cmp - "$L/paired-Codex.json"
python3 -IB "$A/v28-plan/gates-Codex.py" "$R/dpt.py" "$K/gates" "$(archive_for_version 24)" | cmp - "$L/gates-Codex.json"
python3 -IB "$L/build-check-Codex.py" "$R/dpt.py" | cmp - "$L/build-check-Codex.json"
```

## How to read the records

- The older matrix reserves `base` for the original v28 check. The wrapper verifies v29 against v28 and v30 against v29 before comparing trials with v30. The review runner filters by variant name. The 469-path comparison uses the 12 groups present in both arms. The interaction runner explicitly repeats the missing `mixed` and `compound` groups as part of 404 retention cases. Panel counts overlap.
- The replay proxy stops at the first changed model request, action or observation. The primary replay covers 74 histories, including five correct refusals. Older archives have eight unmatched continuations. The per-task exceptions preserve the original matched prefix and reason. A fixed synthetic buyer or scripted model is a controlled branch, independent of any historical continuation.
- Earlier checks retain their original incomplete expectations. Nothing here establishes a score increase or clears submission. The chosen source must pass fresh build, identity, security and originality checks when installed.
