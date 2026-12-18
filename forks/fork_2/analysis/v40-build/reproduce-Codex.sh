#!/usr/bin/env bash
# Reproduce from private/oro with the v40 distribution and original recording archives.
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
T40=$A/v40-build
V=$F/agent.py
D=$F/dist/agent.py
K=${1:-$(mktemp -d)}
mkdir -p "$K"
printf 'Temporary trials and reports in %s\n' "$K"
R=$K/arms
IX=$K/sources.json
B40=$A/v40-plan
U=$K/refined
UC=$K/refined.json
C=$U/rqev.py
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
python3 -IB "$B40/trials-Codex.py" "$J" > "$K/first.json"
cmp "$K/first.json" "$B40/first-Codex.json"
python3 -IB "$B40/sources-Codex.py" "$R" > "$K/sources.json"
cmp "$K/sources.json" "$B40/sources-Codex.json"
python3 -IB "$B40/refined-Codex.py" "$U" > "$K/refined.json"
cmp "$K/refined.json" "$B40/refined-Codex.json"
cmp "$U/u39.py" "$F/agent_v39.py"
cmp "$D" "$V"
cmp "$D" "$C"
cp "$D" "$C"
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R" "$U" "$F"/agent_v{24,25,26,27,29}.py
python3 -IB "$T40/corpus-Codex.py" > "$K/corpus.json"
cmp "$K/corpus.json" "$T40/corpus-Codex.json"

pids=()
(
    python3 -IB "$W36/checks-Codex.py" build "$U" "$UC" > "$K/build.json" 2> "$K/build.err"
) &
pids+=("$!")
(
    python3 -IB "$G/gates-Codex.py" "$C" "$K/review-gates" "$D24" > "$K/gates.json" 2> "$K/gates.err"
    cmp "$K/gates.json" "$B40/gates-Codex.json"
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" matrix "$U" "$UC" base,u39,room,r,q,e,v,rq,ev,rqe,rqv,rev,qev,rqev 4 "$D26" > "$K/matrix.json" 2> "$K/matrix.err"
    cmp "$K/matrix.json" "$B40/matrix-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$W36/interaction-Codex.py" "$U" "$UC" > "$K/interaction.json" 2> "$K/interaction.err"
    cmp "$K/interaction.json" "$B40/interaction-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$W/joint-Codex.py" "$U" "$UC" > "$K/joint.json" 2> "$K/joint.err"
    cmp "$K/joint.json" "$B40/joint-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$P/endpoints-Codex.py" "$U" "$UC" base,u39,rqev > "$K/endpoints.json" 2> "$K/endpoints.err"
    cmp "$K/endpoints.json" "$B40/endpoints-Codex.json"
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$U" "$UC" u39,rqev 2 "$N" > "$K/grid.json" 2> "$K/grid.err"
    cmp "$K/grid.json" "$B40/grid-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$U" "$UC" rqev 3 "$D27" "$D26" "$D25" "$D24" > "$K/past.json" 2> "$K/past.err"
    cmp "$K/past.json" "$B40/past-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$P/reserve-check-Codex.py" "$U" "$UC" base,u39,rqev > "$K/reserve.json" 2> "$K/reserve.err"
    cmp "$K/reserve.json" "$B40/reserve-Codex.json"
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" paired "$U" "$UC" "$K/review-paired" "$D25" > "$K/paired.json" 2> "$K/paired.err"
    cmp "$K/paired.json" "$B40/paired-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-panel-Codex.py" "$U/base.py" "$C" > "$K/entry.json" 2> "$K/entry.err"
    cmp "$K/entry.json" "$B40/entry-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-challenge-Codex.py" "$U/base.py" "$C" > "$K/extra.json" 2> "$K/extra.err"
    cmp "$K/extra.json" "$B40/extra-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B36/history-Codex.py" "$X36" "$U"/{u39,r,rqev}.py > "$K/history.json" 2> "$K/history.err"
    cmp "$K/history.json" "$B40/history-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B36/probe-Codex.py" "$X36" "$U"/{u39,q,rqev}.py > "$K/probe.json" 2> "$K/probe.err"
    cmp "$K/probe.json" "$B40/probe-Codex.json"
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B40/studies-Codex.py" cross "$U" "$UC" > "$K/cross.json" 2> "$K/cross.err"
    cmp "$K/cross.json" "$B40/cross-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B40/sequence-Codex.py" "$U"/{u39,room,r,q,e,v,rq,re,rv,qe,qv,ev,rqe,rqv,rev,qev,rqev}.py > "$K/grants.json" 2> "$K/grants.err"
    cmp "$K/grants.json" "$B40/grants-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B40/trace-Codex.py" "$J"/{u39,intake,full}.py "$C" > "$K/trace.json" 2> "$K/trace.err"
    cmp "$K/trace.json" "$B40/trace-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B40/views-Codex.py" "$U/u39.py" "$C" > "$K/views.json" 2> "$K/views.err"
    cmp "$K/views.json" "$B40/views-Codex.json"
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B40/studies-Codex.py" stores "$U" "$UC" > "$K/stores.json" 2> "$K/stores.err"
    cmp "$K/stores.json" "$B40/stores-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B40/studies-Codex.py" public "$U" "$UC" > "$K/public.json" 2> "$K/public.err"
    cmp "$K/public.json" "$B40/public-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B40/studies-Codex.py" pressure "$U" "$UC" > "$K/pressure.json" 2> "$K/pressure.err"
    cmp "$K/pressure.json" "$B40/pressure-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B40/entry-lock-Codex.py" "$R"/{u39,l,qev,lqev}.py > "$K/draft.json" 2> "$K/draft.err"
    cmp "$K/draft.json" "$B40/draft-Codex.json"
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B40/studies-Codex.py" fresh "$U" "$UC" > "$K/fresh.json" 2> "$K/fresh.err"
    cmp "$K/fresh.json" "$B40/fresh-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B40/adjacent-Codex.py" "$U"/{u39,room,r,q,e,v,rq,re,rv,qe,qv,ev,rqe,rqv,rev,qev,rqev}.py > "$K/adjacent.json" 2> "$K/adjacent.err"
    cmp "$K/adjacent.json" "$B40/adjacent-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B40/entry-lock-Codex.py" "$U"/{u39,room,r,q,e,v,rq,re,rv,qe,qv,ev,rqe,rqv,rev,qev,rqev}.py > "$K/live.json" 2> "$K/live.err"
    cmp "$K/live.json" "$B40/live-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B40/unseen-Codex.py" "$U"/{u39,r,qev,rqev}.py > "$K/unseen.json" 2> "$K/unseen.err"
    cmp "$K/unseen.json" "$B40/unseen-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B40/horizons-Codex.py" "$U"/{u39,rqev}.py > "$K/horizons.json" 2> "$K/horizons.err"
    cmp "$K/horizons.json" "$B40/horizons-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B40/separate-Codex.py" "$U"/{u39,rqev}.py > "$K/separate.json" 2> "$K/separate.err"
    cmp "$K/separate.json" "$B40/separate-Codex.json"
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" preserve "$U" "$UC" > "$K/preserve.json" 2> "$K/preserve.err"
    cmp "$K/preserve.json" "$B40/preserve-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B/choice-Codex.py" "$X37" "$U"/{u39,r,v,rqev}.py "$J/blanket.py" > "$K/choice.json" 2> "$K/choice.err"
    cmp "$K/choice.json" "$B40/choice-Codex.json"
    python3 -IB "$B40/permissions-Codex.py" "$J"/{u39,room,intake,reply,first,full,blanket}.py > "$K/pilot.json" 2> "$K/pilot.err"
    cmp "$K/pilot.json" "$B40/pilot-Codex.json"
    python3 -IB "$B40/sequence-Codex.py" "$J"/{u39,full}.py > "$K/second.json" 2> "$K/second.err"
    cmp "$K/second.json" "$B40/second-Codex.json"
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$B36/stock-check-Codex.py" "$U"/{u39,e,rqev}.py > "$K/stock.json" 2> "$K/stock.err"
    cmp "$K/stock.json" "$B40/stock-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B36/banner-Codex.py" "$U"/{u39,v,rqev}.py > "$K/banner.json" 2> "$K/banner.err"
    cmp "$K/banner.json" "$B40/banner-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B36/choice-width-Codex.py" "$C" > "$K/width.json" 2> "$K/width.err"
    cmp "$K/width.json" "$B40/width-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-Codex.py" "$X36" "$U"/{u39,q,rqev}.py > "$K/coverage.json" 2> "$K/coverage.err"
    cmp "$K/coverage.json" "$B40/coverage-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-pairs-Codex.py" "$X36" "$U"/{u39,q,rqev}.py > "$K/pairs.json" 2> "$K/pairs.err"
    cmp "$K/pairs.json" "$B40/pairs-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$W36/relay-Codex.py" "$U"/{base,u39,rqev}.py > "$K/relay.json" 2> "$K/relay.err"
    cmp "$K/relay.json" "$B40/relay-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B/length-Codex.py" "$U"/{u39,rqev}.py > "$K/length.json" 2> "$K/length.err"
    cmp "$K/length.json" "$B40/length-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B/literal-Codex.py" "$U"/{u39,rqev}.py > "$K/literal.json" 2> "$K/literal.err"
    cmp "$K/literal.json" "$B40/literal-Codex.json"
    python3 -IB -X pycache_prefix="$K/cache" "$B/purpose-Codex.py" "$U/u39.py" "$U"/{q,rqev}.py > "$K/purpose.json" 2> "$K/purpose.err"
    cmp "$K/purpose.json" "$B40/purpose-Codex.json"
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$T40/stores-Codex.py" "$U" "$UC" > "$K/additional.json" 2> "$K/additional.err"
    cmp "$K/additional.json" "$T40/additional-Codex.json"
) &
pids+=("$!")
failed=0
for pid in "${pids[@]}"; do
    wait "$pid" || failed=1
done
if ((failed)); then echo "Inspect logs under $K" >&2; exit 1; fi
python3 -IB -X pycache_prefix="$K/cache" "$T40/repeat-Codex.py" "$U" > "$K/repeat.json"
cmp "$K/repeat.json" "$T40/repeat-Codex.json"
python3 -IB "$T40/audit-Codex.py" "$K" | cmp - "$T40/audit-Codex.json"
if python3 -IB "$T40/audit-Codex.py" --release 2> "$K/stop"; then exit 1; fi
grep -Fx 'Release blocked by unauthorized payments and cart changes.' "$K/stop"
