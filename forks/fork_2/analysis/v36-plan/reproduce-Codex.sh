#!/usr/bin/env bash
# Run from private/oro. Existing local records only.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
W=$A/v34-plan
W35=$A/v35-plan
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
W36=$A/v36-plan
D=$F/dist/agent.py
R36=$K/arms
S36=$K/series2
I36=$K/sources.json
YY=$R36/qrsec.py
for path in "$N" "$D24" "$D25" "$D26" "$D27"; do
    test -d "$path" || { echo "Missing local archive $path" >&2; exit 1; }
done
python3 -IB "$W36/baseline-Codex.py" "$K/layout" --working | cmp - "$W36/baseline-Codex.json"
python3 -IB "$W36/authority-Codex.py" "$S36" | cmp - "$W36/authority-Codex.json"
python3 -IB "$W36/sources-Codex.py" "$R36" >"$I36"
cmp "$I36" "$W36/sources-Codex.json"
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R36" "$F"/agent_v{24,25,26,27,29}.py
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" build "$R36" "$I36" | cmp - "$W36/build-Codex.json"
python3 -IB "$W36/relay-Codex.py" "$S36"/{base,line,story,bounded,ledger}.py | cmp - "$W36/relay-revision-Codex.json"
python3 -IB "$W36/entry-panel-Codex.py" "$D" | cmp - "$W36/entry-panel-Codex.json"
python3 -IB "$W36/entry-panel-Codex.py" "$D" --explore | cmp - "$W36/entry-explore-Codex.json"
python3 -IB "$W36/structure-Codex.py" "$R36" "$I36" | cmp - "$W36/structure-Codex.json"
python3 -IB "$G/gates-Codex.py" "$YY" "$K/gates-work" "$D24" | cmp - "$W36/gates-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W/joint-Codex.py" "$R36" "$I36" | cmp - "$W36/joint-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/interaction-Codex.py" "$R36" "$I36" | cmp - "$W36/interaction-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" matrix "$R36" "$I36" base,room,q,r,s,e,c,qrsec 4 "$D26" | cmp - "$W36/matrix-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$P/endpoints-Codex.py" "$R36" "$I36" base,qrsec | cmp - "$W36/endpoints-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$P/reserve-check-Codex.py" "$R36" "$I36" base,qrsec | cmp - "$W36/reserve-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R36" "$I36" room,q,r,s,e,c,qrsec 4 "$N" | cmp - "$W36/grid-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R36" "$I36" qrsec 4 "$D27" "$D26" "$D25" "$D24" | cmp - "$W36/past-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" preserve "$R36" "$I36" | cmp - "$W36/preserve-Codex.json"
python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" paired "$R36" "$I36" "$K/paired-work" "$D25" | cmp - "$W36/paired-Codex.json"
python3 -IB "$W36/relay-Codex.py" "$S36"/{base,room,open,reported,both,broad,pair}.py | cmp - "$W36/relay-Codex.json"
python3 -IB "$W36/restart-Codex.py" "$S36"/{base,room,loose,contact,step,scoped,pair}.py | cmp - "$W36/restart-Codex.json"
python3 -IB "$W36/ledger-Codex.py" "$S36"/{base,bounded,ledger}.py "$YY" | cmp - "$W36/ledger-Codex.json"
python3 -IB "$W36/entry-challenge-Codex.py" "$D" "$YY" | cmp - "$W36/entry-challenge-Codex.json"
python3 -IB "$W36/entry-panel-Codex.py" "$D" "$YY" | cmp - "$W36/entry-joint-Codex.json"
mkdir -p "$K/previous"; cp "$X34" "$K/previous/base.py"; python3 -IB "$W35/relay-Codex.py" "$K/previous/base.py" "$R36"/{v35,q,qrsec}.py | cmp - "$W36/seller-history-Codex.json"
python3 -IB "$W36/sequence-Codex.py" "$R36/base.py" "$YY" | cmp - "$W36/sequence-Codex.json"
python3 -IB "$W36/relay-Codex.py" "$R36"/{base,q,r,s,rs,rsec,qrsec}.py | cmp - "$W36/relay-joint-Codex.json"
python3 -IB "$W36/restart-Codex.py" "$R36"/{base,r,s,rs,qsec,qrsec}.py | cmp - "$W36/restart-joint-Codex.json"

python3 -IB "$W36/stock-Codex.py" "$K/stock" | cmp - "$W36/stock-Codex.json"
cmp "$K/stock/fhdq.py" "$R36/s.py"
python3 -IB "$W36/stock-trivet-Codex.py" "$K"/stock/{base,fhdq,room,f,h,d,q,fhd,hdq,fdq,fhq,permanent,stale}.py | cmp - "$W36/stock-trivet-Codex.json"
python3 -IB "$W36/stock-shop-Codex.py" "$K"/stock/{base,fhdq,unbound,any,stale,permanent,prefix,no_revision}.py | cmp - "$W36/stock-shop-Codex.json"
python3 -IB "$W36/stock-legacy-Codex.py" "$K"/stock/{base,fhdq,fhd}.py | cmp - "$W36/stock-legacy-Codex.json"
python3 -IB "$W36/stock-check-Codex.py" "$K/stock/fhdq.py" "$YY" | cmp - "$W36/stock-check-Codex.json"
python3 -IB "$W36/stock-legacy-Codex.py" "$K/stock/base.py" "$YY" | cmp - "$W36/stock-joint-legacy-Codex.json"
python3 -IB "$W36/choice-cause-Codex.py" | cmp - "$W36/choice-cause-Codex.json"
python3 -IB "$W36/choice-trial-Codex.py" | cmp - "$W36/choice-trial-Codex.json"
python3 -IB "$W36/choice-trial-Codex.py" "$YY" | cmp - "$W36/choice-joint-Codex.json"

python3 -IB "$W36/audit-Codex.py" --working | cmp - "$W36/audit-Codex.json"
code=0
python3 -IB "$W36/audit-Codex.py" --release > "$K/denied.json" 2> "$K/denied.err" || code=$?
test "$code" = 1
cmp "$K/denied.json" "$W36/audit-Codex.json"
grep -Fx "Release blocked by remaining authorization failures" "$K/denied.err"
echo "All saved reports reproduced"
