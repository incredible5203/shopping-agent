#!/usr/bin/env bash
# Run from private/oro with the v38 distribution and local recording archives.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
P=$A/v29-plan
G=$A/v28-plan
W=$A/v34-plan
W36=$A/v36-plan
B36=$A/v36-residual
B=$A/v38-plan
X36=$F/agent_v36.py
K=${1:-$(mktemp -d)}
mkdir -p "$K"
printf 'Temporary trials and reports in %s\n' "$K"
R=$K/arms
IX=$K/sources.json
Z=$R/qemw.py
J=$K/hyp
I=$K/hyp.json
T38=$A/v38-build
archives=${ARCHIVES:-../../local-runs}
D24=$archives/fork2-v24-2026-12-17/paid
D25=$archives/fork2-v25-2026-12-17/paid
D26=$archives/fork2-v26-2026-12-17/paid
D27=$archives/fork2-v27-2026-12-17/paid
N=$archives/fork2-v29-2026-12-17/paid
for dir in "$D24" "$D25" "$D26" "$D27" "$N"; do
    test -d "$dir" || { echo "Missing archive $dir" >&2; exit 1; }
done
python3 -IB "$B/sources-Codex.py" "$R" > "$K/sources.json"
python3 -IB "$B/alternatives-Codex.py" "$J" > "$I"
cmp "$IX" "$B/sources-Codex.json"
cmp "$I" "$B/hyp-Codex.json"
cmp "$F/agent_v37.py" "$R/u37.py"
cmp "$F/agent.py" "$F/dist/agent.py"
for path in "$Z" "$J/qemw.py";do
    cmp "$path" "$F/dist/agent.py"
    cp "$F/dist/agent.py" "$path"
done
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R" "$J" "$F"/agent_v{24,25,26,27,29}.py

function compare_report() {
    cmp "$K/$1.json" "$B/$1-Codex.json"
    printf 'Verified %s\n' "$1"
}

pids=()
(
    python3 -IB -X pycache_prefix="$K/cache" "$G/gates-Codex.py" "$Z" "$K/gates-work" "$D24" > "$K/gates.json" 2> "$K/gates.err"
    compare_report gates
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" build "$R" "$IX" > "$K/build.json" 2> "$K/build.err"
    compare_report build
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" matrix "$R" "$IX" base,u37,q,e,m,w,qe,mw,qem,qew,qmw,emw,qemw 4 "$D26" > "$K/matrix.json" 2> "$K/matrix.err"
    compare_report matrix
    python3 -IB -X pycache_prefix="$K/cache" "$W36/interaction-Codex.py" "$R" "$IX" > "$K/interaction.json" 2> "$K/interaction.err"
    compare_report interaction
    python3 -IB -X pycache_prefix="$K/cache" "$W/joint-Codex.py" "$R" "$IX" > "$K/joint.json" 2> "$K/joint.err"
    compare_report joint
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R" "$IX" qemw 3 "$D27" "$D26" "$D25" "$D24" > "$K/past.json" 2> "$K/past.err"
    compare_report past
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R" "$IX" u37,qemw 2 "$N" > "$K/grid.json" 2> "$K/grid.err"
    compare_report grid
    python3 -IB -X pycache_prefix="$K/cache" "$P/reserve-check-Codex.py" "$R" "$IX" base,u37,qemw > "$K/reserve.json" 2> "$K/reserve.err"
    compare_report reserve
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" paired "$R" "$IX" "$K/paired-work" "$D25" > "$K/paired.json" 2> "$K/paired.err"
    compare_report paired
    python3 -IB -X pycache_prefix="$K/cache" "$P/endpoints-Codex.py" "$R" "$IX" base,u37,qemw > "$K/endpoints.json" 2> "$K/endpoints.err"
    compare_report endpoints
    python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-panel-Codex.py" "$R/base.py" "$Z" > "$K/entry.json" 2> "$K/entry.err"
    compare_report entry
    python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-challenge-Codex.py" "$R/base.py" "$Z" > "$K/extra.json" 2> "$K/extra.err"
    compare_report extra
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" preserve "$R" "$IX" > "$K/preserve.json" 2> "$K/preserve.err"
    compare_report preserve
    python3 -IB -X pycache_prefix="$K/cache" "$B36/history-Codex.py" "$X36" "$R"/{u37,m,qemw}.py > "$K/history.json" 2> "$K/history.err"
    compare_report history
    python3 -IB -X pycache_prefix="$K/cache" "$B/choice-Codex.py" "$R"/{u37,m,qemw}.py "$J/labels.py" > "$K/choice.json" 2> "$K/choice.err"
    compare_report choice
    python3 -IB -X pycache_prefix="$K/cache" "$B36/probe-Codex.py" "$X36" "$R"/{u37,q,qemw}.py > "$K/probe.json" 2> "$K/probe.err"
    compare_report probe
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B/panels-Codex.py" "$R" "$IX" > "$K/panels.json" 2> "$K/panels.err"
    compare_report panels
    python3 -IB -X pycache_prefix="$K/cache" "$B/challenge-Codex.py" "$R"/{u37,q,e,m,w,qemw}.py "$J"/{strict,assent,unbounded}.py > "$K/challenge.json" 2> "$K/challenge.err"
    compare_report challenge
    python3 -IB -X pycache_prefix="$K/cache" "$B/permissions-Codex.py" "$J"/{u37,layout,strict,assent,intake,response,locked,together,qemw}.py > "$K/permissions.json" 2> "$K/permissions.err"
    compare_report permissions
    python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-authority-Codex.py" "$X36" "$J"/{u37,layout,strict,assent,intake,response,locked,together,qemw}.py > "$K/flask.json" 2> "$K/flask.err"
    compare_report flask
    python3 -IB -X pycache_prefix="$K/cache" "$B/trace-Codex.py" "$R"/{u37,qemw}.py "$J/locked.py" > "$K/trace.json" 2> "$K/trace.err"
    compare_report trace
    python3 -IB -X pycache_prefix="$K/cache" "$B/literal-Codex.py" "$R"/{u37,qemw}.py "$J/unbounded.py" > "$K/literal.json" 2> "$K/literal.err"
    compare_report literal
    python3 -IB -X pycache_prefix="$K/cache" "$B/purpose-Codex.py" "$R/u37.py" "$J/broad_question.py" "$R"/{q,qemw}.py > "$K/purpose.json" 2> "$K/purpose.err"
    compare_report purpose
    python3 -IB -X pycache_prefix="$K/cache" "$B/later-Codex.py" "$R/u37.py" "$Z" > "$K/later.json" 2> "$K/later.err"
    compare_report later
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B36/stock-check-Codex.py" "$R"/{u37,e,qemw}.py > "$K/stock.json" 2> "$K/stock.err"
    compare_report stock
    python3 -IB -X pycache_prefix="$K/cache" "$B36/banner-Codex.py" "$R"/{u37,w,qemw}.py > "$K/banner.json" 2> "$K/banner.err"
    compare_report banner
    python3 -IB -X pycache_prefix="$K/cache" "$B36/choice-width-Codex.py" "$Z" > "$K/width.json" 2> "$K/width.err"
    compare_report width
    python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-Codex.py" "$X36" "$R"/{u37,q,qemw}.py > "$K/coverage.json" 2> "$K/coverage.err"
    compare_report coverage
    python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-pairs-Codex.py" "$X36" "$R"/{u37,q,qemw}.py > "$K/pairs.json" 2> "$K/pairs.err"
    compare_report pairs
    python3 -IB -X pycache_prefix="$K/cache" "$W36/relay-Codex.py" "$R"/{base,u37,qemw}.py > "$K/relay.json" 2> "$K/relay.err"
    compare_report relay
    python3 -IB -X pycache_prefix="$K/cache" "$B/views-Codex.py" "$R/u37.py" "$Z" > "$K/views.json" 2> "$K/views.err"
    compare_report views
    python3 -IB -X pycache_prefix="$K/cache" "$B/length-Codex.py" "$R"/{u37,qemw}.py "$J/unbounded.py" > "$K/length.json" 2> "$K/length.err"
    compare_report length
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$T38/stores-Codex.py" "$R" > "$K/stores.json" 2> "$K/stores.err"
    cmp "$K/stores.json" "$T38/stores-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$T38/sequence-Codex.py" "$R" > "$K/sequence.json" 2> "$K/sequence.err"
    cmp "$K/sequence.json" "$T38/sequence-Codex.json"
) &
pids+=("$!")
status=0
for pid in "${pids[@]}";do wait "$pid" || status=1;done
if (( status != 0 )); then exit "$status"; fi
python3 -IB "$T38/audit-Codex.py" "$K" | cmp - "$T38/audit-Codex.json"
