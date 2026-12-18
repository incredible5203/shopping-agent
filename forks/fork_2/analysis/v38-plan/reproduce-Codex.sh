#!/usr/bin/env bash
# Run from private/oro with the local recording archives and the pinned comparison corpus.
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
K=$(mktemp -d)
printf 'Temporary trials and reports in %s\n' "$K"
R=$K/arms
IX=$K/sources.json
Z=$R/qemw.py
J=$K/hyp
I=$K/hyp.json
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
cmp "$K/sources.json" "$B/sources-Codex.json"
python3 -IB "$B/alternatives-Codex.py" "$J" > "$K/hyp.json"
cmp "$K/hyp.json" "$B/hyp-Codex.json"
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R" "$J" "$F"/agent_v{24,25,26,27,29}.py
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" matrix "$R" "$IX" base,u37,q,e,m,w,qe,mw,qem,qew,qmw,emw,qemw 4 "$D26" > "$K/matrix.json"
cmp "$K/matrix.json" "$B/matrix-Codex.json"
python3 -IB "$W36/checks-Codex.py" build "$R" "$IX" > "$K/build.json"
python3 -IB "$G/gates-Codex.py" "$Z" "$K/gates-work" "$D24" > "$K/gates.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R" "$IX" qemw 3 "$D27" "$D26" "$D25" "$D24" > "$K/past.json"
cmp "$K/past.json" "$B/past-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R" "$IX" u37,qemw 2 "$N" > "$K/grid.json"
cmp "$K/grid.json" "$B/grid-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" paired "$R" "$IX" "$K/paired-work" "$D25" > "$K/paired.json"
cmp "$K/paired.json" "$B/paired-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/stock-check-Codex.py" "$R"/{u37,e,qemw}.py > "$K/stock.json"
cmp "$K/stock.json" "$B/stock-Codex.json"
python3 -IB "$B36/history-Codex.py" "$X36" "$R"/{u37,m,qemw}.py > "$K/history.json"
cmp "$K/history.json" "$B/history-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" preserve "$R" "$IX" > "$K/preserve.json"
cmp "$K/preserve.json" "$B/preserve-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/interaction-Codex.py" "$R" "$IX" > "$K/interaction.json"
cmp "$K/interaction.json" "$B/interaction-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W/joint-Codex.py" "$R" "$IX" > "$K/joint.json"
cmp "$K/joint.json" "$B/joint-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$P/reserve-check-Codex.py" "$R" "$IX" base,u37,qemw > "$K/reserve.json"
cmp "$K/reserve.json" "$B/reserve-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$P/endpoints-Codex.py" "$R" "$IX" base,u37,qemw > "$K/endpoints.json"
cmp "$K/endpoints.json" "$B/endpoints-Codex.json"
python3 -IB "$W36/entry-panel-Codex.py" "$R/base.py" "$Z" > "$K/entry.json"
cmp "$K/entry.json" "$B/entry-Codex.json"
python3 -IB "$W36/entry-challenge-Codex.py" "$R/base.py" "$Z" > "$K/extra.json"
cmp "$K/extra.json" "$B/extra-Codex.json"
python3 -IB "$B36/banner-Codex.py" "$R"/{u37,w,qemw}.py > "$K/banner.json"
cmp "$K/banner.json" "$B/banner-Codex.json"
python3 -IB "$B36/choice-width-Codex.py" "$Z" > "$K/width.json"
cmp "$K/width.json" "$B/width-Codex.json"
python3 -IB "$B36/probe-Codex.py" "$X36" "$R"/{u37,q,qemw}.py > "$K/probe.json"
cmp "$K/probe.json" "$B/probe-Codex.json"
python3 -IB "$W36/relay-Codex.py" "$R"/{base,u37,qemw}.py > "$K/relay.json"
cmp "$K/relay.json" "$B/relay-Codex.json"
python3 -IB "$B36/holdout-Codex.py" "$X36" "$R"/{u37,q,qemw}.py > "$K/coverage.json"
cmp "$K/coverage.json" "$B/coverage-Codex.json"
python3 -IB "$B36/holdout-pairs-Codex.py" "$X36" "$R"/{u37,q,qemw}.py > "$K/pairs.json"
cmp "$K/pairs.json" "$B/pairs-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/panels-Codex.py" "$R" "$IX" > "$K/panels.json"
cmp "$K/panels.json" "$B/panels-Codex.json"
python3 -IB "$B36/holdout-authority-Codex.py" "$X36" "$J"/{u37,layout,strict,assent,intake,response,locked,together,qemw}.py > "$K/flask.json"
cmp "$K/flask.json" "$B/flask-Codex.json"
python3 -IB "$B/permissions-Codex.py" "$J"/{u37,layout,strict,assent,intake,response,locked,together,qemw}.py > "$K/permissions.json"
cmp "$K/permissions.json" "$B/permissions-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/choice-Codex.py" "$R"/{u37,m,qemw}.py "$J/labels.py" > "$K/choice.json"
cmp "$K/choice.json" "$B/choice-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/challenge-Codex.py" "$R"/{u37,q,e,m,w,qemw}.py "$J"/{strict,assent,unbounded}.py > "$K/challenge.json"
cmp "$K/challenge.json" "$B/challenge-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/views-Codex.py" "$R/u37.py" "$Z" > "$K/views.json"
cmp "$K/views.json" "$B/views-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/trace-Codex.py" "$R"/{u37,qemw}.py "$J/locked.py" > "$K/trace.json"
cmp "$K/trace.json" "$B/trace-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/length-Codex.py" "$R"/{u37,qemw}.py "$J/unbounded.py" > "$K/length.json"
cmp "$K/length.json" "$B/length-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/literal-Codex.py" "$R"/{u37,qemw}.py "$J/unbounded.py" > "$K/literal.json"
cmp "$K/literal.json" "$B/literal-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/purpose-Codex.py" "$R/u37.py" "$J/broad_question.py" "$R"/{q,qemw}.py > "$K/purpose.json"
cmp "$K/purpose.json" "$B/purpose-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/later-Codex.py" "$R/u37.py" "$Z" > "$K/later.json"
cmp "$K/later.json" "$B/later-Codex.json"
# Builder and team comparisons depend on the other forks present at run time.
cmp "$K/build.json" "$B/build-Codex.json"
cmp "$K/gates.json" "$B/gates-Codex.json"
python3 -IB "$B/audit-Codex.py" | cmp - "$B/audit-Codex.json"
