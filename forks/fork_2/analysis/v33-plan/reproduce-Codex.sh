#!/usr/bin/env bash
# Run in the private/oro Git root with the archived local transcripts available.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v29-plan
Q=$A/v29-review
G=$A/v28-plan
L=$A/v33-plan
K=$(mktemp -d)
printf 'Temporary directory %s\n' "$K"
Z=$K/arms
E=$K/extended
R=$K/revised
M=$K/pins.json
H=$K/extended.json
I=$K/revised.json
N=../../local-runs/fork2-v29-2026-12-17/paid
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D27=../../local-runs/fork2-v27-2026-12-17/paid
python3 -IB "$L/sources-Codex.py" "$Z" > "$M"
python3 -IB "$L/sources-Codex.py" "$E" --extended > "$H"
python3 -IB "$L/revision-Codex.py" "$R" > "$I"
cmp "$M" "$L/sources-Codex.json"
cmp "$H" "$L/extended-Codex.json"
cmp "$I" "$L/revised-Codex.json"

compare_trial() {
    local name=$1
    shift
    python3 -IB "$L/$name-Codex.py" "$@" > "$K/$name.json"
    cmp "$K/$name.json" "$L/$name-Codex.json"
}
for n in structure request cross cross-trace route budget preserve cart-followup
do
    compare_trial "$n" "$R"
done
for n in cart-check cart-stores cart-regrant
do
    compare_trial "$n" "$Z/o.py" "$Z/co.py"
done
for n in choice-replay choice-store choice-preference choice-revision choice-entry basket-stores basket-fields
do
    compare_trial "$n"
done
python3 -IB "$L/choice-preference-Codex.py" --revised | cmp - "$L/choice-revised-Codex.json"
compare_trial basket-history "$N"
compare_trial basket-evidence "$N"
compare_trial basket-check

# Initial cancellation and offer experiment
python3 -IB "$L/build-check-Codex.py" "$Z/co.py" > "$K/build.json"
python3 -IB "$G/gates-Codex.py" "$Z/co.py" "$K/gates-work" "$D24" > "$K/gates.json"
python3 -IB "$L/paired-Codex.py" "$Z/co.py" "$K/paired-work" "$D25" "$M" > "$K/paired.json"
python3 -IB "$L/matrix-Codex.py" "$Z" "$D26" "$M" > "$K/matrix.json"
python3 -IB "$Q/compare-Codex.py" "$Z" "$M" > "$K/compare.json"
python3 -IB "$P/endpoints-Codex.py" "$Z" "$M" base,c,o,co > "$K/endpoints.json"
python3 -IB "$P/reserve-check-Codex.py" "$Z" "$M" base,c,o,co > "$K/reserve.json"
python3 -IB "$L/replay-Codex.py" "$Z" "$M" c,o,co 4 "$N" > "$K/grid.json"
python3 -IB "$L/replay-Codex.py" "$Z" "$M" co 6 "$D27" "$D26" "$D25" "$D24" > "$K/past.json"

# Extended preference experiment
python3 -IB "$L/build-check-Codex.py" "$E/cop.py" > "$K/build-ext.json"
python3 -IB "$G/gates-Codex.py" "$E/cop.py" "$K/gates-ext-rerun" "$D24" > "$K/gates-ext.json"
python3 -IB "$L/paired-Codex.py" "$E/cop.py" "$K/paired-ext-work" "$D25" "$H" > "$K/paired-ext.json"
python3 -IB "$L/matrix-Codex.py" "$E" "$D26" "$H" > "$K/matrix-ext.json"
python3 -IB "$Q/compare-Codex.py" "$E" "$H" > "$K/compare-ext.json"
python3 -IB "$P/endpoints-Codex.py" "$E" "$H" base,c,o,co,p,cp,op,cop > "$K/endpoints-ext.json"
python3 -IB "$P/reserve-check-Codex.py" "$E" "$H" base,c,o,co,p,cp,op,cop > "$K/reserve-ext.json"
python3 -IB "$L/replay-Codex.py" "$E" "$H" p,cp,op,cop 4 "$N" > "$K/grid-ext.json"
python3 -IB "$L/replay-Codex.py" "$E" "$H" cop 6 "$D27" "$D26" "$D25" "$D24" > "$K/past-ext.json"

# Revised development proposal
python3 -IB "$L/build-check-Codex.py" "$R/reop.py" > "$K/build-final.json"
python3 -IB "$G/gates-Codex.py" "$R/reop.py" "$K/gates-final-work" "$D24" > "$K/gates-final.json"
python3 -IB "$L/paired-Codex.py" "$R/reop.py" "$K/paired-final-rerun" "$D25" "$I" > "$K/paired-final.json"
python3 -IB "$L/matrix-Codex.py" "$R" "$D26" "$I" > "$K/matrix-final.json"
python3 -IB "$Q/compare-Codex.py" "$R" "$I" > "$K/compare-final.json"
python3 -IB "$P/endpoints-Codex.py" "$R" "$I" base,r,e,o,p,re,ro,rp,op,reo,rep,rop,reop > "$K/endpoints-final.json"
python3 -IB "$P/reserve-check-Codex.py" "$R" "$I" base,r,e,o,p,re,ro,rp,op,reo,rep,rop,reop > "$K/reserve-final.json"
python3 -IB "$L/replay-Codex.py" "$R" "$I" r,e,o,p,re,ro,rp,op,reo,rep,rop,reop 5 "$N" > "$K/grid-final.json"
python3 -IB "$L/replay-Codex.py" "$R" "$I" reop 6 "$D27" "$D26" "$D25" "$D24" > "$K/past-final.json"

python3 -IB "$L/regression-Codex.py" "$K" > "$K/regression.json"
cmp "$K/regression.json" "$L/regression-Codex.json"
compare_trial audit
