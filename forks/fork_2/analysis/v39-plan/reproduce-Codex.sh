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
B39=$A/v39-plan
X37=$F/agent_v37.py
X36=$F/agent_v36.py
K=$(mktemp -d)
printf 'Temporary trials and reports in %s\n' "$K"
R=$K/arms
IX=$K/sources.json
Z=$R/vote.py
J=$K/test
archives=${ARCHIVES:-../../local-runs}
D24=$archives/fork2-v24-2026-12-17/paid
D25=$archives/fork2-v25-2026-12-17/paid
D26=$archives/fork2-v26-2026-12-17/paid
D27=$archives/fork2-v27-2026-12-17/paid
N=$archives/fork2-v29-2026-12-17/paid
for dir in "$D24" "$D25" "$D26" "$D27" "$N"; do
    test -d "$dir" || { echo "Missing archive $dir" >&2; exit 1; }
done
python3 -IB "$B39/sources-Codex.py" "$R" > "$K/sources.json"
cmp "$K/sources.json" "$B39/sources-Codex.json"
python3 -IB "$B39/alternatives-Codex.py" "$J" > "$K/test.json"
cmp "$K/test.json" "$B39/test-Codex.json"
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R" "$F"/agent_v{24,25,26,27,29}.py
python3 -IB "$W36/checks-Codex.py" build "$R" "$IX" > "$K/build.json"
cmp "$K/build.json" "$B39/build-Codex.json"
python3 -IB "$G/gates-Codex.py" "$Z" "$K/gates-work" "$D24" > "$K/gates.json"
cmp "$K/gates.json" "$B39/gates-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" matrix "$R" "$IX" base,u38,room,v,o,t,e,vo,te,vot,voe,vte,ote,vote 4 "$D26" > "$K/matrix.json"
cmp "$K/matrix.json" "$B39/matrix-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/interaction-Codex.py" "$R" "$IX" > "$K/interaction.json"
cmp "$K/interaction.json" "$B39/interaction-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W/joint-Codex.py" "$R" "$IX" > "$K/joint.json"
cmp "$K/joint.json" "$B39/joint-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R" "$IX" vote 3 "$D27" "$D26" "$D25" "$D24" > "$K/past.json"
cmp "$K/past.json" "$B39/past-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R" "$IX" u38,vote 2 "$N" > "$K/grid.json"
cmp "$K/grid.json" "$B39/grid-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$P/reserve-check-Codex.py" "$R" "$IX" base,u38,vote > "$K/reserve.json"
cmp "$K/reserve.json" "$B39/reserve-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" paired "$R" "$IX" "$K/paired-work" "$D25" > "$K/paired.json"
cmp "$K/paired.json" "$B39/paired-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$P/endpoints-Codex.py" "$R" "$IX" base,u38,vote > "$K/endpoints.json"
cmp "$K/endpoints.json" "$B39/endpoints-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-panel-Codex.py" "$R/base.py" "$Z" > "$K/entry.json"
cmp "$K/entry.json" "$B39/entry-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-challenge-Codex.py" "$R/base.py" "$Z" > "$K/extra.json"
cmp "$K/extra.json" "$B39/extra-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" preserve "$R" "$IX" > "$K/preserve.json"
cmp "$K/preserve.json" "$B39/preserve-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/history-Codex.py" "$X36" "$R"/{u38,o,vote}.py > "$K/history.json"
cmp "$K/history.json" "$B39/history-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/choice-Codex.py" "$X37" "$R"/{u38,o,v,vote}.py "$J/wide.py" > "$K/choice.json"
cmp "$K/choice.json" "$B39/choice-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/probe-Codex.py" "$X36" "$R"/{u38,t,vote}.py > "$K/probe.json"
cmp "$K/probe.json" "$B39/probe-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/stock-check-Codex.py" "$R"/{u38,e,vote}.py > "$K/stock.json"
cmp "$K/stock.json" "$B39/stock-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/banner-Codex.py" "$R"/{u38,v,vote}.py > "$K/banner.json"
cmp "$K/banner.json" "$B39/banner-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/choice-width-Codex.py" "$Z" > "$K/width.json"
cmp "$K/width.json" "$B39/width-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-Codex.py" "$X36" "$R"/{u38,t,vote}.py > "$K/coverage.json"
cmp "$K/coverage.json" "$B39/coverage-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-pairs-Codex.py" "$X36" "$R"/{u38,t,vote}.py > "$K/pairs.json"
cmp "$K/pairs.json" "$B39/pairs-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/relay-Codex.py" "$R"/{base,u38,vote}.py > "$K/relay.json"
cmp "$K/relay.json" "$B39/relay-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/length-Codex.py" "$R"/{u38,vote}.py > "$K/length.json"
cmp "$K/length.json" "$B39/length-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/literal-Codex.py" "$R"/{u38,vote}.py > "$K/literal.json"
cmp "$K/literal.json" "$B39/literal-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/purpose-Codex.py" "$R/u38.py" "$R"/{t,vote}.py > "$K/purpose.json"
cmp "$K/purpose.json" "$B39/purpose-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B39/cross-Codex.py" "$R" "$IX" > "$K/cross.json"
cmp "$K/cross.json" "$B39/cross-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B39/fresh-Codex.py" "$R" "$IX" "$J" > "$K/fresh.json"
cmp "$K/fresh.json" "$B39/fresh-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B39/permissions-Codex.py" "$J"/{u38,layout,sticky,intake,reply,previous,rights,together,vote}.py > "$K/permissions.json"
cmp "$K/permissions.json" "$B39/permissions-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B39/revision-Codex.py" "$J" "$K/revision" > "$K/revision.json"
cmp "$K/revision.json" "$B39/revision-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B39/views-Codex.py" "$R/u38.py" "$Z" > "$K/views.json"
cmp "$K/views.json" "$B39/views-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B39/trace-Codex.py" "$R/u38.py" "$Z" "$J/rights.py" "$K/revision/revised.py" > "$K/trace.json"
cmp "$K/trace.json" "$B39/trace-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B39/public-Codex.py" "$R" "$IX" > "$K/public.json"
cmp "$K/public.json" "$B39/public-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B39/pressure-Codex.py" "$R/u38.py" "$Z" > "$K/pressure.json"
cmp "$K/pressure.json" "$B39/pressure-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B39/optional-Codex.py" "$R/u38.py" > "$K/optional.json"
cmp "$K/optional.json" "$B39/optional-Codex.json"
python3 -IB "$B39/audit-Codex.py" > "$K/audit.json"
cmp "$K/audit.json" "$B39/audit-Codex.json"
if python3 -IB "$B39/audit-Codex.py" --release 2> "$K/stop"; then exit 1; fi
grep -Fx 'Unapproved charges and cart edits remain. Release is blocked.' "$K/stop"
