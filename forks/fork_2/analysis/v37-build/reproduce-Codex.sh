#!/usr/bin/env bash
# Run in private/oro with the v37 distribution. No network or paid runner.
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
K=${1:-$(mktemp -d)}
mkdir -p "$K"
printf 'Temporary directory %s\n' "$K"
R=$K/final
IX=$K/final.json
FC=$R/absc.py
for path in "$N" "$D24" "$D25" "$D26" "$D27"; do
    test -d "$path" || { echo "Missing local archive $path" >&2; exit 1; }
done

function compare_report() {
    cmp "$K/$1.json" "$B36/$1-Codex.json"
    printf 'Verified %s\n' "$1"
}

python3 -IB "$B36/final-Codex.py" "$R" > "$IX"
compare_report final
cmp "$R/qrsec.py" "$F/agent_v36.py"
cmp "$F/dist/agent.py" "$F/agent.py"
cmp "$F/dist/agent.py" "$FC"
cp "$F/dist/agent.py" "$FC"
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R" "$F"/agent_v{24,25,26,27,29}.py

pids=()
(
    python3 -IB -X pycache_prefix="$K/cache" "$G/gates-Codex.py" "$FC" "$K/final-gate-work" "$D24" > "$K/final-gates.json"
    compare_report final-gates
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" preserve "$R" "$IX" > "$K/final-preserve.json"
    compare_report final-preserve
    python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-authority-Codex.py" "$R"/{qrsec,a,b,ab,absc}.py > "$K/final-authority.json"
    compare_report final-authority
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" matrix "$R" "$IX" base,qrsec,room,a,b,s,c,ab,abs,abc,asc,bsc,absc 4 "$D26" > "$K/final-matrix.json"
    compare_report final-matrix
    python3 -IB -X pycache_prefix="$K/cache" "$W36/interaction-Codex.py" "$R" "$IX" > "$K/final-interaction.json"
    compare_report final-interaction
    python3 -IB -X pycache_prefix="$K/cache" "$W/joint-Codex.py" "$R" "$IX" > "$K/final-joint.json"
    compare_report final-joint
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R" "$IX" absc 3 "$D27" "$D26" "$D25" "$D24" > "$K/final-past.json"
    compare_report final-past
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R" "$IX" qrsec,absc 2 "$N" > "$K/final-grid.json"
    compare_report final-grid
    python3 -IB -X pycache_prefix="$K/cache" "$P/reserve-check-Codex.py" "$R" "$IX" base,qrsec,absc > "$K/final-reserve.json"
    compare_report final-reserve
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" paired "$R" "$IX" "$K/final-paired-work" "$D25" > "$K/final-paired.json"
    compare_report final-paired
    python3 -IB -X pycache_prefix="$K/cache" "$P/endpoints-Codex.py" "$R" "$IX" base,qrsec,absc > "$K/final-endpoints.json"
    compare_report final-endpoints
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B36/subsets-Codex.py" "$R" "$IX" > "$K/final-subsets.json"
    compare_report final-subsets
    python3 -IB -X pycache_prefix="$K/cache" "$B36/choice-extended-Codex.py" "$FC" > "$K/final-choice.json"
    compare_report final-choice
    python3 -IB -X pycache_prefix="$K/cache" "$B36/history-Codex.py" "$R"/{qrsec,ab,absc}.py > "$K/final-history.json"
    compare_report final-history
    python3 -IB -X pycache_prefix="$K/cache" "$B36/stock-check-Codex.py" "$FC" > "$K/final-stock.json"
    compare_report final-stock
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B36/probe-Codex.py" "$R"/{qrsec,a,b,ab,absc}.py > "$K/final-probe.json"
    compare_report final-probe
    python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-Codex.py" "$R"/{qrsec,a,b,ab,absc}.py > "$K/final-holdout.json"
    compare_report final-holdout
    python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-pairs-Codex.py" "$R"/{qrsec,a,b,ab,absc}.py > "$K/final-pairs.json"
    compare_report final-pairs
    python3 -IB -X pycache_prefix="$K/cache" "$B36/banner-Codex.py" "$R"/{qrsec,c,absc}.py > "$K/final-banner.json"
    compare_report final-banner
    python3 -IB -X pycache_prefix="$K/cache" "$W36/relay-Codex.py" "$R"/{base,qrsec,absc}.py > "$K/final-relay.json"
    compare_report final-relay
    python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-panel-Codex.py" "$R/base.py" "$FC" > "$K/final-entries.json"
    compare_report final-entries
    python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-challenge-Codex.py" "$R/base.py" "$FC" > "$K/final-extra.json"
    compare_report final-extra
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" build "$R" "$IX" > "$K/final-build.json"
    compare_report final-build
) &
pids+=("$!")
status=0
for pid in "${pids[@]}"; do wait "$pid" || status=1; done
exit "$status"
