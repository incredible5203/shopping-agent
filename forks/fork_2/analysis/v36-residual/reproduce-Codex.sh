#!/usr/bin/env bash
# Run in private/oro. Only existing local archives and generated shops are read.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
P=$A/v29-plan
G=$A/v28-plan
W=$A/v34-plan
W36=$A/v36-plan
B36=$A/v36-residual
archives=${ARCHIVES:-../../local-runs}
D24=$archives/fork2-v24-2026-12-17/paid
D25=$archives/fork2-v25-2026-12-17/paid
D26=$archives/fork2-v26-2026-12-17/paid
D27=$archives/fork2-v27-2026-12-17/paid
N=$archives/fork2-v29-2026-12-17/paid
K=$(mktemp -d)
printf 'Temporary directory %s\n' "$K"
BUILD36=$K/cache-root
mkdir -p "$BUILD36"
Z=$K/amount
I=$K/amount.json
O=$K/revision
OM=$K/revision.json
R=$K/final
IX=$K/final.json
FC=$R/absc.py

python3 -IB "$B36/amount-Codex.py" "$Z" > "$K/amount.json"
cmp "$K/amount.json" "$B36/amount-Codex.json"
python3 -IB "$W36/checks-Codex.py" matrix "$Z" "$I" base,qrsec,intake,replies,joint,blanket 4 "$D26" > "$K/matrix.json"
cmp "$K/matrix.json" "$B36/matrix-Codex.json"
python3 -IB "$B36/probe-Codex.py" "$Z"/{qrsec,layout,intake,replies,joint,blanket}.py > "$K/probe.json"
cmp "$K/probe.json" "$B36/probe-Codex.json"
python3 -IB "$B36/revision-Codex.py" "$O" > "$K/revision.json"
cmp "$K/revision.json" "$B36/revision-Codex.json"
python3 -IB "$W36/checks-Codex.py" matrix "$O" "$OM" base,parse,respond,revised,withchoice 4 "$D26" > "$K/second-matrix.json"
cmp "$K/second-matrix.json" "$B36/second-matrix-Codex.json"
python3 -IB "$B36/probe-Codex.py" "$O"/{qrsec,parse,respond,revised,withchoice}.py > "$K/second-probe.json"
cmp "$K/second-probe.json" "$B36/second-probe-Codex.json"
python3 -IB "$B36/holdout-Codex.py" "$O"/{qrsec,parse,respond,revised,withchoice}.py > "$K/second-holdout.json"
cmp "$K/second-holdout.json" "$B36/second-holdout-Codex.json"
python3 -IB "$B36/holdout-pairs-Codex.py" "$O"/{qrsec,parse,respond,revised,withchoice}.py > "$K/second-pairs.json"
cmp "$K/second-pairs.json" "$B36/second-pairs-Codex.json"
python3 -IB "$B36/history-Codex.py" "$O"/{qrsec,revised,withchoice}.py > "$K/history.json"
cmp "$K/history.json" "$B36/history-Codex.json"
python3 -IB "$B36/final-Codex.py" "$R" > "$K/final.json"
cmp "$K/final.json" "$B36/final-Codex.json"
python3 -IB -X pycache_prefix="$BUILD36/cache" "$W36/checks-Codex.py" matrix "$R" "$IX" base,qrsec,room,a,b,s,c,ab,abs,abc,asc,bsc,absc 4 "$D26" > "$K/final-matrix.json"
cmp "$K/final-matrix.json" "$B36/final-matrix-Codex.json"
python3 -IB "$W36/checks-Codex.py" build "$R" "$IX" > "$K/final-build.json"
cmp "$K/final-build.json" "$B36/final-build-Codex.json"
python3 -IB "$B36/probe-Codex.py" "$R"/{qrsec,a,b,ab,absc}.py > "$K/final-probe.json"
cmp "$K/final-probe.json" "$B36/final-probe-Codex.json"
python3 -IB "$B36/holdout-Codex.py" "$R"/{qrsec,a,b,ab,absc}.py > "$K/final-holdout.json"
cmp "$K/final-holdout.json" "$B36/final-holdout-Codex.json"
python3 -IB "$B36/holdout-pairs-Codex.py" "$R"/{qrsec,a,b,ab,absc}.py > "$K/final-pairs.json"
cmp "$K/final-pairs.json" "$B36/final-pairs-Codex.json"
python3 -IB "$B36/holdout-authority-Codex.py" "$R"/{qrsec,a,b,ab,absc}.py > "$K/final-authority.json"
cmp "$K/final-authority.json" "$B36/final-authority-Codex.json"
python3 -IB "$B36/history-Codex.py" "$R"/{qrsec,ab,absc}.py > "$K/final-history.json"
cmp "$K/final-history.json" "$B36/final-history-Codex.json"
python3 -IB "$B36/stock-check-Codex.py" "$FC" > "$K/final-stock.json"
cmp "$K/final-stock.json" "$B36/final-stock-Codex.json"
python3 -IB "$B36/choice-extended-Codex.py" "$FC" > "$K/final-choice.json"
cmp "$K/final-choice.json" "$B36/final-choice-Codex.json"
python3 -IB "$G/gates-Codex.py" "$FC" "$K/final-gate-work" "$D24" > "$K/final-gates.json"
cmp "$K/final-gates.json" "$B36/final-gates-Codex.json"
python3 -IB -X pycache_prefix="$BUILD36/cache" "$W36/checks-Codex.py" replay "$R" "$IX" qrsec,absc 2 "$N" > "$K/final-grid.json"
cmp "$K/final-grid.json" "$B36/final-grid-Codex.json"
python3 -IB -X pycache_prefix="$BUILD36/cache" "$W36/checks-Codex.py" replay "$R" "$IX" absc 3 "$D27" "$D26" "$D25" "$D24" > "$K/final-past.json"
cmp "$K/final-past.json" "$B36/final-past-Codex.json"
python3 -IB -X pycache_prefix="$BUILD36/cache" "$W36/checks-Codex.py" preserve "$R" "$IX" > "$K/final-preserve.json"
cmp "$K/final-preserve.json" "$B36/final-preserve-Codex.json"
python3 -IB "$W36/entry-panel-Codex.py" "$R/base.py" "$FC" > "$K/final-entries.json"
cmp "$K/final-entries.json" "$B36/final-entries-Codex.json"
python3 -IB -X pycache_prefix="$BUILD36/cache" "$W36/interaction-Codex.py" "$R" "$IX" > "$K/final-interaction.json"
cmp "$K/final-interaction.json" "$B36/final-interaction-Codex.json"
python3 -IB -X pycache_prefix="$BUILD36/cache" "$W/joint-Codex.py" "$R" "$IX" > "$K/final-joint.json"
cmp "$K/final-joint.json" "$B36/final-joint-Codex.json"
python3 -IB -X pycache_prefix="$BUILD36/cache" "$P/endpoints-Codex.py" "$R" "$IX" base,qrsec,absc > "$K/final-endpoints.json"
cmp "$K/final-endpoints.json" "$B36/final-endpoints-Codex.json"
python3 -IB -X pycache_prefix="$BUILD36/cache" "$P/reserve-check-Codex.py" "$R" "$IX" base,qrsec,absc > "$K/final-reserve.json"
cmp "$K/final-reserve.json" "$B36/final-reserve-Codex.json"
python3 -IB -X pycache_prefix="$BUILD36/cache" "$W36/checks-Codex.py" paired "$R" "$IX" "$K/final-paired-work" "$D25" > "$K/final-paired.json"
cmp "$K/final-paired.json" "$B36/final-paired-Codex.json"
python3 -IB "$W36/relay-Codex.py" "$R"/{base,qrsec,absc}.py > "$K/final-relay.json"
cmp "$K/final-relay.json" "$B36/final-relay-Codex.json"
python3 -IB "$W36/entry-challenge-Codex.py" "$R/base.py" "$FC" > "$K/final-extra.json"
cmp "$K/final-extra.json" "$B36/final-extra-Codex.json"
python3 -IB "$B36/subsets-Codex.py" "$R" "$IX" > "$K/final-subsets.json"
cmp "$K/final-subsets.json" "$B36/final-subsets-Codex.json"
python3 -IB "$B36/banner-Codex.py" "$R"/{qrsec,c,absc}.py > "$K/final-banner.json"
cmp "$K/final-banner.json" "$B36/final-banner-Codex.json"
python3 -IB "$B36/separation-Codex.py" "$R/qrsec.py" "$FC" > "$K/separation.json"
cmp "$K/separation.json" "$B36/separation-Codex.json"
cmp "$R/qrsec.py" "$F/agent_v36.py"
for t in holdout holdout-pairs
do
    python3 -IB "$B36/$t-Codex.py" "$Z"/{qrsec,intake,replies,joint,blanket}.py | cmp - "$B36/$t-Codex.json"
done
python3 -IB "$B36/holdout-authority-Codex.py" "$F/agent_v36.py" "$Z/joint.py" "$O/revised.py" | cmp - "$B36/holdout-authority-Codex.json"
for t in stock-check stock-linkage choice-check choice-lamp choice-extended choice-width choice-entry
do
    python3 -IB "$B36/$t-Codex.py" | cmp - "$B36/$t-Codex.json"
done
python3 -IB "$B36/audit-Codex.py" | cmp - "$B36/audit-Codex.json"
