# Offline evidence for the fork_2 v32 decision

December 17, 2026 · [Final plan](../../update-plan-agent-v32-Codex-2026-12-17.md) · [Initial protocol](protocol-Codex.md) · [Additional adverse test](context-protocol-Codex.md) · [Audit](audit-Codex.json)

Use the development source at `238619bab` and the frozen v30 file. The generators read the exact v31 files from Git, even after the development branch advances. [The initial manifest](screen-Codex.json) identifies the rejected readers. [The revised manifest](sources-Codex.json) pins each of 16 combinations. Unless explicitly labeled as the first screen, DTOS refers to the revised candidate. All candidate files remain temporary. No new provider calls or shop transactions took place.

| Question | Report | Reproducible evidence |
|---|---|---|
| Did the buyer actually change what can be paid? | [Denials, ceilings and the question history](intake-results-Codex.md) | [New stores](intake-Codex.json), [context challenge](context-Codex.json), [entry and state swaps](intake-entry-Codex.json) |
| Could a valid selection delete a ceiling? | [Offer analysis](offer-results-Codex.md) | [Earlier failures](offer-prior-Codex.json), [new receipts](offer-store-Codex.json), [entry](offer-entry-Codex.json), [tight limits](offer-tight-Codex.json) |
| Can a rejected checkout lead to a forbidden edit? | [Stock analysis](stock-results-Codex.md) | [Original recovery panel](stock-check-Codex.json), [new stores](stock-stores-Codex.json), [combined runs](stock-joint-Codex.json), [archived events](stock-history-Codex.json) |
| Were needs lost before a write, and can a revised budget be missed? | [Basket analysis](basket-results-Codex.md) | [First edits](basket-history-Codex.json), [contact trials](basket-stores-Codex.json), [budget counterexamples](basket-limit-Codex.json), [revised source control](basket-final-Codex.json) |
| Which changes interact? | [Inherited build receipts](panels-Codex.json) and [prior checks](prior-Codex.json) | [Combined sequences](interaction-Codex.json), [49 groups](matrix-Codex.json), [review](compare-Codex.json), [endpoints](endpoints-Codex.json), [reserves](reserve-Codex.json) |
| What evidence transfers to prior races? | [Exact v29 hits](history-Codex.json) | [v29 replay](grid-Codex.json), [older replays](past-Codex.json), [matched variants](paired-dtos-Codex.json) |
| Was a viable item available at the last decision? | [Single-item evidence](singles-results-Codex.md) | [Reconstructed outcomes](singles-Codex.json), [decision probes](decisions-Codex.json) |
| Which code can change? | [Independent structure](structure-Codex.json) | [Source pins](sources-Codex.json), [isolated builder](build-dtos-Codex.json), [independent checks](gates-dtos-Codex.json) |

## Verify committed evidence

Use CPython 3.12 with assertions enabled in the `private/oro` Git root. The audit regenerates both candidate sets, rechecks structure and outcomes, and hashes the committed reports. Use `--current` only while the working and distributed sources are still v31. Omit the option after a later build. The audit does not rerun every store or transcript.

```bash
set -euo pipefail
A=forks/fork_2/analysis
U=$A/v32-plan
python3 -IB "$U/audit-Codex.py" --current | cmp - "$U/audit-Codex.json"
```

## Reproduce the trials

Run the following sections in the same shell from the Git root. The local evaluation archives are necessary for the historical checks only. The builder uses a temporary output inside the analysis directory. Its comparison set and the team scan depend on the repository snapshot.

```bash
set -euo pipefail
A=forks/fork_2/analysis
U=$A/v32-plan
K=$(mktemp -d)
Z=$K/arms
M=$K/pins.json
arms=d,t,o,s,dt,do,ds,to,ts,os,dto,dts,dos,tos,dtos
archive_for_version() {
    printf '%s' "../../local-runs/fork2-v$1-2026-12-17/paid"
}
N=$(archive_for_version 29)
python3 -IB "$U/sources-Codex.py" "$K/screen" --screen | cmp - "$U/screen-Codex.json"
python3 -IB "$U/sources-Codex.py" "$Z" > "$M"
cmp "$M" "$U/sources-Codex.json"
python3 -IB "$U/context-Codex.py" "$K/screen" "$Z" | cmp - "$U/context-Codex.json"
python3 -IB "$U/intake-store-Codex.py" "$Z" | cmp - "$U/intake-Codex.json"
python3 -IB "$U/panels-Codex.py" "$Z" build | cmp - "$U/panels-Codex.json"
python3 -IB "$U/panels-Codex.py" "$Z" planning | cmp - "$U/prior-Codex.json"
for n in intake-entry structure interaction offer-store offer-entry offer-tight stock-joint basket-final
do
    python3 -IB "$U/$n-Codex.py" "$Z" | cmp - "$U/$n-Codex.json"
done
for n in offer-prior stock-check stock-stores basket-stores basket-check
do
    python3 -IB "$U/$n-Codex.py" | cmp - "$U/$n-Codex.json"
done
python3 -IB "$U/basket-limit-Codex.py" "$K/screen/dtos.py" | cmp - "$U/basket-limit-Codex.json"
for n in basket-history stock-history
do
    python3 -IB "$U/$n-Codex.py" "$N" | cmp - "$U/$n-Codex.json"
done
```

```bash
python3 -IB "$U/history-Codex.py" "$N" "$Z" | cmp - "$U/history-Codex.json"
python3 -IB "$U/singles-Codex.py" "$N" | cmp - "$U/singles-Codex.json"
python3 -IB "$U/decisions-Codex.py" "$N" "$Z" | cmp - "$U/decisions-Codex.json"
python3 -IB "$U/replay-Codex.py" "$Z" "$M" "$arms" 4 "$N" | cmp - "$U/grid-Codex.json"
python3 -IB "$U/replay-Codex.py" "$Z" "$M" dto,dtos 7 "$(archive_for_version 27)" "$(archive_for_version 26)" "$(archive_for_version 25)" "$(archive_for_version 24)" | cmp - "$U/past-Codex.json"
python3 -IB "$U/matrix-Codex.py" "$Z" "$(archive_for_version 26)" "$M" | cmp - "$U/matrix-Codex.json"
python3 -IB "$A/v29-review/compare-Codex.py" "$Z" "$M" | cmp - "$U/compare-Codex.json"
for n in endpoints reserve-check
do
    python3 -IB "$A/v29-plan/$n-Codex.py" "$Z" "$M" "base,$arms" | cmp - "$U/${n%-check}-Codex.json"
done
python3 -IB "$U/paired-Codex.py" "$Z/dtos.py" "$K/pairs" "$(archive_for_version 25)" "$M" | cmp - "$U/paired-dtos-Codex.json"
python3 -IB "$A/v28-plan/gates-Codex.py" "$Z/dtos.py" "$K/gates" "$(archive_for_version 24)" | cmp - "$U/gates-dtos-Codex.json"
python3 -IB "$U/build-check-Codex.py" "$Z/dtos.py" | cmp - "$U/build-dtos-Codex.json"
```

The historical matrix reserves `base` for its v28 oracle during reconstruction. It checks v29, v30 and v31 successively before comparing against v31. The review script runs two additional groups for its control. Compare only the 469 common paths. The interaction runner explicitly includes the missing mixed and compound groups among 404 preservation cases. Counts overlap across panels. The replay proxy stops at a changed request, action or observation. The basket intervention has its own affected prefixes. No changed continuation supplies a scored gain.
