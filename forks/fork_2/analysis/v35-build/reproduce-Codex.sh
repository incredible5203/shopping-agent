#!/usr/bin/env bash
# Run at the v35 development snapshot from private/oro. No paid calls.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
W=$A/v34-plan
W35=$A/v35-plan
T=$A/v35-build
X34=$F/agent_v34.py
P=$A/v29-plan
G=$A/v28-plan
archives=${ARCHIVES:-../../local-runs}
D24=$archives/fork2-v24-2026-12-17/paid
D25=$archives/fork2-v25-2026-12-17/paid
D26=$archives/fork2-v26-2026-12-17/paid
D27=$archives/fork2-v27-2026-12-17/paid
N=$archives/fork2-v29-2026-12-17/paid
K=$(mktemp -d)
printf 'Temporary directory %s\n' "$K"
H35=$K/v35
mkdir "$H35"
R35=$H35/arms
Z35=$H35/experiments
I35=$H35/sources.json
YS=$R35/qasec.py
compare_report() {
    cmp "$H35/$1.json" "$W35/$1-Codex.json"
}
python3 -IB "$W35/sources-Codex.py" "$X34" "$R35" > "$I35"
compare_report sources
cmp "$X34" "$R35/base.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cmp "$YS" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$YS"
python3 -IB "$W35/conditions-Codex.py" "$X34" "$Z35" > "$H35/experiments.json"
compare_report experiments
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R35" "$Z35" "$F"/agent_v{24,25,26,27,29}.py
python3 -IB "$W35/limits-Codex.py" "$Z35"/{base,room,ban,grant,both,turns,sticky,cart,bound,bind_ban,bind_grant,bind_both,bind_turns,bind_sticky}.py > "$H35/limits.json"
compare_report limits
python3 -IB "$W35/relay-Codex.py" "$Z35"/{base,room,mask,blanket,shopper}.py > "$H35/relay.json"
compare_report relay
python3 -IB "$W35/stock-stores-Codex.py" "$Z35"/{base,turns,bound,bind_turns}.py > "$H35/bound-stock.json"
compare_report bound-stock
python3 -IB "$W35/stock-past-Codex.py" "$Z35"/{base,turns,bound,bind_turns}.py > "$H35/bound-old.json"
compare_report bound-old
python3 -IB -X pycache_prefix="$K/cache" "$W35/checks-Codex.py" build "$R35" "$I35"  > "$H35/build.json"
compare_report build
python3 -IB -X pycache_prefix="$K/cache" "$G/gates-Codex.py" "$YS" "$H35/checks" "$D24" > "$H35/gates.json"
compare_report gates
python3 -IB -X pycache_prefix="$K/cache" "$W35/checks-Codex.py" matrix "$R35" "$I35" "base,room,q,a,s,e,c,qasec" 4 "$D26" > "$H35/matrix.json"
compare_report matrix
python3 -IB -X pycache_prefix="$K/cache" "$W35/checks-Codex.py" replay "$R35" "$I35" "room,q,a,s,e,c,qasec" 4 "$N" > "$H35/grid.json"
compare_report grid
python3 -IB -X pycache_prefix="$K/cache" "$W35/checks-Codex.py" replay "$R35" "$I35" qasec 4 "$D27" "$D26" "$D25" "$D24" > "$H35/past.json"
compare_report past
python3 -IB -X pycache_prefix="$K/cache" "$W/joint-Codex.py" "$R35" "$I35" > "$H35/joint.json"
compare_report joint
python3 -IB -X pycache_prefix="$K/cache" "$W35/checks-Codex.py" paired "$R35" "$I35" "$H35/paired-work" "$D25" > "$H35/paired.json"
compare_report paired
python3 -IB -X pycache_prefix="$K/cache" "$W35/checks-Codex.py" preserve "$R35" "$I35"  > "$H35/preserve.json"
compare_report preserve
python3 -IB -X pycache_prefix="$K/cache" "$W35/limits-Codex.py" "$R35"/{base,a,s,as,qasec}.py > "$H35/limits-final.json"
compare_report limits-final
python3 -IB -X pycache_prefix="$K/cache" "$W35/relay-Codex.py" "$R35"/{base,q,qasec}.py > "$H35/relay-final.json"
compare_report relay-final
python3 -IB -X pycache_prefix="$K/cache" "$P/endpoints-Codex.py" "$R35" "$I35" base,qasec > "$H35/endpoints.json"
compare_report endpoints
python3 -IB -X pycache_prefix="$K/cache" "$P/reserve-check-Codex.py" "$R35" "$I35" base,qasec > "$H35/reserve.json"
compare_report reserve
python3 -IB "$W35/structure-Codex.py" "$R35" "$I35" > "$H35/structure.json"
compare_report structure
python3 -IB "$W35/audit-Codex.py" > "$H35/audit.json"
compare_report audit

for study in entry stock choice
do
    python3 -IB "$T/$study-replay-Codex.py" | cmp - "$T/$study-replay-Codex.json"
done
for study in entry stock choice terms
do
    python3 -IB "$T/$study-Codex.py" | cmp - "$T/$study-Codex.json"
done
python3 -IB "$T/audit-Codex.py" "$H35" | cmp - "$T/audit-Codex.json"
