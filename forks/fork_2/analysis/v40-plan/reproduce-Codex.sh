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
Z=$R/lqev.py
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
python3 -IB "$B40/permissions-Codex.py" "$J"/{u39,room,intake,reply,first,full,blanket}.py > "$K/pilot.json"
cmp "$K/pilot.json" "$B40/pilot-Codex.json"
python3 -IB "$B40/sequence-Codex.py" "$J"/{u39,full}.py > "$K/second.json"
cmp "$K/second.json" "$B40/second-Codex.json"
python3 -IB "$B40/sources-Codex.py" "$R" > "$K/sources.json"
cmp "$K/sources.json" "$B40/sources-Codex.json"
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R" "$F"/agent_v{24,25,26,27,29}.py
python3 -IB -X pycache_prefix="$K/cache" "$B40/entry-lock-Codex.py" "$R"/{u39,l,qev,lqev}.py > "$K/draft.json"
cmp "$K/draft.json" "$B40/draft-Codex.json"
python3 -IB "$B40/refined-Codex.py" "$U" > "$K/refined.json"
cmp "$K/refined.json" "$B40/refined-Codex.json"
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$U"
python3 -IB -X pycache_prefix="$K/cache" "$B40/horizons-Codex.py" "$U"/{u39,rqev}.py > "$K/horizons.json"
cmp "$K/horizons.json" "$B40/horizons-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/adjacent-Codex.py" "$U"/{u39,room,r,q,e,v,rq,re,rv,qe,qv,ev,rqe,rqv,rev,qev,rqev}.py > "$K/adjacent.json"
cmp "$K/adjacent.json" "$B40/adjacent-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/separate-Codex.py" "$U"/{u39,rqev}.py > "$K/separate.json"
cmp "$K/separate.json" "$B40/separate-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" matrix "$U" "$UC" base,u39,room,r,q,e,v,rq,ev,rqe,rqv,rev,qev,rqev 4 "$D26" > "$K/matrix.json"
cmp "$K/matrix.json" "$B40/matrix-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/interaction-Codex.py" "$U" "$UC" > "$K/interaction.json"
cmp "$K/interaction.json" "$B40/interaction-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W/joint-Codex.py" "$U" "$UC" > "$K/joint.json"
cmp "$K/joint.json" "$B40/joint-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$U" "$UC" rqev 3 "$D27" "$D26" "$D25" "$D24" > "$K/past.json"
cmp "$K/past.json" "$B40/past-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$U" "$UC" u39,rqev 2 "$N" > "$K/grid.json"
cmp "$K/grid.json" "$B40/grid-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$P/reserve-check-Codex.py" "$U" "$UC" base,u39,rqev > "$K/reserve.json"
cmp "$K/reserve.json" "$B40/reserve-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" paired "$U" "$UC" "$K/review-paired" "$D25" > "$K/paired.json"
cmp "$K/paired.json" "$B40/paired-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$P/endpoints-Codex.py" "$U" "$UC" base,u39,rqev > "$K/endpoints.json"
cmp "$K/endpoints.json" "$B40/endpoints-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-panel-Codex.py" "$U/base.py" "$C" > "$K/entry.json"
cmp "$K/entry.json" "$B40/entry-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-challenge-Codex.py" "$U/base.py" "$C" > "$K/extra.json"
cmp "$K/extra.json" "$B40/extra-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" preserve "$U" "$UC" > "$K/preserve.json"
cmp "$K/preserve.json" "$B40/preserve-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/history-Codex.py" "$X36" "$U"/{u39,r,rqev}.py > "$K/history.json"
cmp "$K/history.json" "$B40/history-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/choice-Codex.py" "$X37" "$U"/{u39,r,v,rqev}.py "$J/blanket.py" > "$K/choice.json"
cmp "$K/choice.json" "$B40/choice-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/probe-Codex.py" "$X36" "$U"/{u39,q,rqev}.py > "$K/probe.json"
cmp "$K/probe.json" "$B40/probe-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/stock-check-Codex.py" "$U"/{u39,e,rqev}.py > "$K/stock.json"
cmp "$K/stock.json" "$B40/stock-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/banner-Codex.py" "$U"/{u39,v,rqev}.py > "$K/banner.json"
cmp "$K/banner.json" "$B40/banner-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/choice-width-Codex.py" "$C" > "$K/width.json"
cmp "$K/width.json" "$B40/width-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-Codex.py" "$X36" "$U"/{u39,q,rqev}.py > "$K/coverage.json"
cmp "$K/coverage.json" "$B40/coverage-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B36/holdout-pairs-Codex.py" "$X36" "$U"/{u39,q,rqev}.py > "$K/pairs.json"
cmp "$K/pairs.json" "$B40/pairs-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/relay-Codex.py" "$U"/{base,u39,rqev}.py > "$K/relay.json"
cmp "$K/relay.json" "$B40/relay-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/length-Codex.py" "$U"/{u39,rqev}.py > "$K/length.json"
cmp "$K/length.json" "$B40/length-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/literal-Codex.py" "$U"/{u39,rqev}.py > "$K/literal.json"
cmp "$K/literal.json" "$B40/literal-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B/purpose-Codex.py" "$U/u39.py" "$U"/{q,rqev}.py > "$K/purpose.json"
cmp "$K/purpose.json" "$B40/purpose-Codex.json"
python3 -IB "$W36/checks-Codex.py" build "$U" "$UC" > "$K/build.json"
cmp "$K/build.json" "$B40/build-Codex.json"
python3 -IB "$G/gates-Codex.py" "$C" "$K/review-gates" "$D24" > "$K/gates.json"
cmp "$K/gates.json" "$B40/gates-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/sequence-Codex.py" "$U"/{u39,room,r,q,e,v,rq,re,rv,qe,qv,ev,rqe,rqv,rev,qev,rqev}.py > "$K/grants.json"
cmp "$K/grants.json" "$B40/grants-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/studies-Codex.py" cross "$U" "$UC" > "$K/cross.json"
cmp "$K/cross.json" "$B40/cross-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/studies-Codex.py" public "$U" "$UC" > "$K/public.json"
cmp "$K/public.json" "$B40/public-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/studies-Codex.py" fresh "$U" "$UC" > "$K/fresh.json"
cmp "$K/fresh.json" "$B40/fresh-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/studies-Codex.py" stores "$U" "$UC" > "$K/stores.json"
cmp "$K/stores.json" "$B40/stores-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/studies-Codex.py" pressure "$U" "$UC" > "$K/pressure.json"
cmp "$K/pressure.json" "$B40/pressure-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/unseen-Codex.py" "$U"/{u39,r,qev,rqev}.py > "$K/unseen.json"
cmp "$K/unseen.json" "$B40/unseen-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/entry-lock-Codex.py" "$U"/{u39,room,r,q,e,v,rq,re,rv,qe,qv,ev,rqe,rqv,rev,qev,rqev}.py > "$K/live.json"
cmp "$K/live.json" "$B40/live-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/views-Codex.py" "$U/u39.py" "$C" > "$K/views.json"
cmp "$K/views.json" "$B40/views-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$B40/trace-Codex.py" "$J"/{u39,intake,full}.py "$C" > "$K/trace.json"
cmp "$K/trace.json" "$B40/trace-Codex.json"
python3 -IB "$B40/audit-Codex.py" > "$K/audit.json"
cmp "$K/audit.json" "$B40/audit-Codex.json"
if python3 -IB "$B40/audit-Codex.py" --release 2> "$K/stop"; then exit 1; fi
grep -Fx 'Unapproved charges and cart edits remain. Release is blocked.' "$K/stop"
