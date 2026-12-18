#!/usr/bin/env bash
# Run from private/oro with local replay archives. All generated agents stay in temporary storage.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
W=$A/v34-plan
G=$A/v28-plan
P=$A/v29-plan
Q=$A/v29-review
archives=${ARCHIVES:-../../local-runs}
D24=$archives/fork2-v24-2026-12-17/paid
D25=$archives/fork2-v25-2026-12-17/paid
D26=$archives/fork2-v26-2026-12-17/paid
D27=$archives/fork2-v27-2026-12-17/paid
N=$archives/fork2-v29-2026-12-17/paid
for directory in "$D24" "$D25" "$D26" "$D27" "$N"
do
    test -d "$directory"
done

K=$(mktemp -d)
printf 'Temporary directory %s\n' "$K"
Z=$K/parts
J34=$K/revision
R=$K/arms
I=$K/sources.json
C34=$R/dcis.py
ALL34=base,room,d,c,i,s,dc,di,ds,ci,cs,is,dci,dcs,dis,cis,dcis

compare_report() {
    cmp "$K/$1.json" "$W/$1-Codex.json"
}

python3 -IB "$W/capacity-Codex.py" "$Z" > "$K/capacity.json"
compare_report capacity
cp "$Z/base.py" "$Z/v33.py"
python3 -IB "$W/matrix-Codex.py" "$Z" "$D26" "$K/capacity.json" 4 > "$K/capacity-matrix.json"
compare_report capacity-matrix
python3 -IB "$W/seller-Codex.py" "$Z"/{base,room,store,refusal,sticky,clear}.py > "$K/seller.json"
compare_report seller
python3 -IB "$W/revision-Codex.py" "$J34" > "$K/revision.json"
compare_report revision
python3 -IB "$W/matrix-Codex.py" "$J34" "$D26" "$K/revision.json" 4 > "$K/revision-matrix.json"
compare_report revision-matrix
python3 -IB "$W/sources-Codex.py" "$R" > "$I"
compare_report sources
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R" "$F"/agent_v{24,25,26,27,29}.py
python3 -IB "$W/checks-Codex.py" build "$R" "$I" > "$K/build.json"
compare_report build
python3 -IB "$G/gates-Codex.py" "$C34" "$K/gates-work" "$D24" > "$K/gates.json"
compare_report gates
python3 -IB "$W/matrix-Codex.py" "$R" "$D26" "$I" 5 > "$K/matrix.json"
compare_report matrix
python3 -IB -X pycache_prefix="$K/cache" "$W/checks-Codex.py" replay "$R" "$I" "${ALL34#base,}" 5 "$N" > "$K/grid.json"
compare_report grid
python3 -IB "$W/seller-revision-Codex.py" "$J34"/{base,room,event,relay,scoped,both}.py "$R"/{d,dcis}.py > "$K/seller-revision.json"
compare_report seller-revision
python3 -IB "$W/intake-Codex.py" "$C34" > "$K/intake-final.json"
compare_report intake-final
python3 -IB -X pycache_prefix="$K/cache" "$W/checks-Codex.py" replay "$R" "$I" dcis 4 "$D27" "$D26" "$D25" "$D24" > "$K/past.json"
compare_report past
python3 -IB "$W/checks-Codex.py" paired "$R" "$I" "$K/paired-work" "$D25" > "$K/paired.json"
compare_report paired
python3 -IB "$Q/compare-Codex.py" "$R" "$I" > "$K/compare.json"
compare_report compare
python3 -IB "$P/endpoints-Codex.py" "$R" "$I" "$ALL34" > "$K/endpoints.json"
compare_report endpoints
python3 -IB "$P/reserve-check-Codex.py" "$R" "$I" "$ALL34" > "$K/reserve.json"
compare_report reserve
python3 -IB "$W/structure-Codex.py" "$R" "$I" > "$K/structure.json"
compare_report structure
python3 -IB "$W/preserve-Codex.py" "$R" "$I" > "$K/preserve.json"
compare_report preserve
python3 -IB -X pycache_prefix="$K/cache" "$W/history-Codex.py" "$R" "$I" "$N" > "$K/history.json"
compare_report history
python3 -IB "$W/joint-Codex.py" "$R" "$I" > "$K/joint.json"
compare_report joint
python3 -IB "$W/handoff-Codex.py" "$C34" > "$K/handoff.json"
compare_report handoff
python3 -IB "$W/audit-Codex.py" > "$K/audit.json"
compare_report audit
