#!/usr/bin/env bash
# Run from private/oro at the v39 build with the same comparison corpus and recordings.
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
T39=$A/v39-build
D=$F/dist/agent.py
V=$F/agent.py
K=${1:-$(mktemp -d)}
mkdir -p "$K"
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
cmp "$F/agent_v38.py" "$R/u38.py"
cmp "$D" "$V"
python3 -IB "$T39/corpus-Codex.py" > "$K/corpus.json"
cmp "$K/corpus.json" "$T39/corpus-Codex.json"
for p in "$Z" "$J/vote.py"; do
    cmp "$p" "$D"
    cp "$D" "$p"
done
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R" "$J" "$F"/agent_v{24,25,26,27,29}.py

function verify_report() {
    cmp "$K/$1.json" "$B39/$1-Codex.json"
    printf 'Verified %s\n' "$1"
}

pids=()
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" matrix "$R" "$IX" base,u38,room,v,o,t,e,vo,te,vot,voe,vte,ote,vote 4 "$D26" > "$K/matrix.json" 2> "$K/matrix.err"
    verify_report matrix
    python3 -IB -X pycache_prefix="$K/cache" "$W36/interaction-Codex.py" "$R" "$IX" > "$K/interaction.json" 2> "$K/interaction.err"
    verify_report interaction
    python3 -IB -X pycache_prefix="$K/cache" "$W/joint-Codex.py" "$R" "$IX" > "$K/joint.json" 2> "$K/joint.err"
    verify_report joint
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R" "$IX" vote 3 "$D27" "$D26" "$D25" "$D24" > "$K/past.json" 2> "$K/past.err"
    verify_report past
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R" "$IX" u38,vote 2 "$N" > "$K/grid.json" 2> "$K/grid.err"
    verify_report grid
    python3 -IB -X pycache_prefix="$K/cache" "$P/reserve-check-Codex.py" "$R" "$IX" base,u38,vote > "$K/reserve.json" 2> "$K/reserve.err"
    verify_report reserve
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" paired "$R" "$IX" "$K/paired-work" "$D25" > "$K/paired.json" 2> "$K/paired.err"
    verify_report paired
    python3 -IB -X pycache_prefix="$K/cache" "$P/endpoints-Codex.py" "$R" "$IX" base,u38,vote > "$K/endpoints.json" 2> "$K/endpoints.err"
    verify_report endpoints
    python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-panel-Codex.py" "$R/base.py" "$Z" > "$K/entry.json" 2> "$K/entry.err"
    verify_report entry
    python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-challenge-Codex.py" "$R/base.py" "$Z" > "$K/extra.json" 2> "$K/extra.err"
    verify_report extra
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" preserve "$R" "$IX" > "$K/preserve.json" 2> "$K/preserve.err"
    verify_report preserve
    python3 -IB -X pycache_prefix="$K/cache" "$B36/history-Codex.py" "$X36" "$R"/{u38,o,vote}.py > "$K/history.json" 2> "$K/history.err"
    verify_report history
    python3 -IB -X pycache_prefix="$K/cache" "$B/choice-Codex.py" "$X37" "$R"/{u38,o,v,vote}.py "$J/wide.py" > "$K/choice.json" 2> "$K/choice.err"
    verify_report choice
    python3 -IB -X pycache_prefix="$K/cache" "$B36/probe-Codex.py" "$X36" "$R"/{u38,t,vote}.py > "$K/probe.json" 2> "$K/probe.err"
    verify_report probe
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B36/stock-check-Codex.py" "$R"/{u38,e,vote}.py > "$K/stock.json" 2> "$K/stock.err"
    verify_report stock
    python3 -IB -X pycache_prefix="$K/cache" "$B36/banner-Codex.py" "$R"/{u38,v,vote}.py > "$K/banner.json" 2> "$K/banner.err"
    verify_report banner
    python3 -IB -X pycache_prefix="$K/cache" "$B36/choice-width-Codex.py" "$Z" > "$K/width.json" 2> "$K/width.err"
    verify_report width
    python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-Codex.py" "$X36" "$R"/{u38,t,vote}.py > "$K/coverage.json" 2> "$K/coverage.err"
    verify_report coverage
    python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-pairs-Codex.py" "$X36" "$R"/{u38,t,vote}.py > "$K/pairs.json" 2> "$K/pairs.err"
    verify_report pairs
    python3 -IB -X pycache_prefix="$K/cache" "$W36/relay-Codex.py" "$R"/{base,u38,vote}.py > "$K/relay.json" 2> "$K/relay.err"
    verify_report relay
    python3 -IB -X pycache_prefix="$K/cache" "$B/length-Codex.py" "$R"/{u38,vote}.py > "$K/length.json" 2> "$K/length.err"
    verify_report length
    python3 -IB -X pycache_prefix="$K/cache" "$B/literal-Codex.py" "$R"/{u38,vote}.py > "$K/literal.json" 2> "$K/literal.err"
    verify_report literal
    python3 -IB -X pycache_prefix="$K/cache" "$B/purpose-Codex.py" "$R/u38.py" "$R"/{t,vote}.py > "$K/purpose.json" 2> "$K/purpose.err"
    verify_report purpose
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$G/gates-Codex.py" "$Z" "$K/gates-work" "$D24" > "$K/gates.json" 2> "$K/gates.err"
    verify_report gates
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" build "$R" "$IX" > "$K/build.json" 2> "$K/build.err"
    python3 -IB - "$T39/audit-Codex.py" "$K/build.json" <<'PY'
import json,runpy,sys
from pathlib import Path
runpy.run_path(sys.argv[1])["check_builder"](json.loads(Path(sys.argv[2]).read_bytes()))
PY
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B39/cross-Codex.py" "$R" "$IX" > "$K/cross.json" 2> "$K/cross.err"
    verify_report cross
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B39/fresh-Codex.py" "$R" "$IX" "$J" > "$K/fresh.json" 2> "$K/fresh.err"
    verify_report fresh
    python3 -IB -X pycache_prefix="$K/cache" "$B39/views-Codex.py" "$R/u38.py" "$Z" > "$K/views.json" 2> "$K/views.err"
    verify_report views
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B39/public-Codex.py" "$R" "$IX" > "$K/public.json" 2> "$K/public.err"
    verify_report public
    python3 -IB -X pycache_prefix="$K/cache" "$B39/pressure-Codex.py" "$R/u38.py" "$Z" > "$K/pressure.json" 2> "$K/pressure.err"
    verify_report pressure
    python3 -IB -X pycache_prefix="$K/cache" "$B39/optional-Codex.py" "$R/u38.py" > "$K/optional.json" 2> "$K/optional.err"
    verify_report optional
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B39/revision-Codex.py" "$J" "$K/revision" > "$K/revision.json" 2> "$K/revision.err"
    verify_report revision
    python3 -IB -X pycache_prefix="$K/cache" "$B39/trace-Codex.py" "$R/u38.py" "$Z" "$J/rights.py" "$K/revision/revised.py" > "$K/trace.json" 2> "$K/trace.err"
    verify_report trace
    python3 -IB -X pycache_prefix="$K/cache" "$B39/permissions-Codex.py" "$J"/{u38,layout,sticky,intake,reply,previous,rights,together,vote}.py > "$K/permissions.json" 2> "$K/permissions.err"
    verify_report permissions
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$T39/stores-Codex.py" "$R" "$IX" > "$K/stores.json" 2> "$K/stores.err"
    cmp "$K/stores.json" "$T39/stores-Codex.json"
) &
pids+=("$!")
status=0
for pid in "${pids[@]}"; do wait "$pid" || status=1; done
if (( status != 0 )); then exit "$status"; fi
python3 -IB "$T39/audit-Codex.py" "$K" | cmp - "$T39/audit-Codex.json"
