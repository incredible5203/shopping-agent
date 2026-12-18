#!/usr/bin/env bash
# Run from private/oro with the v36 working files. Existing local records only.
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
K=${1:-$(mktemp -d)}
printf 'Temporary directory %s\n' "$K"
W36=$A/v36-plan
D=$K/arms/base.py
R36=$K/arms
S36=$K/series2
I36=$K/sources.json
YY=$R36/qrsec.py
for path in "$N" "$D24" "$D25" "$D26" "$D27"; do
    test -d "$path" || { echo "Missing local archive $path" >&2; exit 1; }
done

function compare_report() {
    local name=$1
    cmp "$K/$name.json" "$W36/$name-Codex.json"
    printf 'Verified %s\n' "$name"
}
python3 -IB "$W36/baseline-Codex.py" "$K/layout" > "$K/baseline.json"
compare_report baseline
python3 -IB "$W36/sources-Codex.py" "$R36" >"$I36"
compare_report sources
cmp "$F/agent.py" "$F/dist/agent.py"
cmp "$F/dist/agent.py" "$YY"
cp "$F/dist/agent.py" "$YY"
python3 -IB "$W36/authority-Codex.py" "$S36" > "$K/authority.json"
compare_report authority
python3 -IB "$W36/stock-Codex.py" "$K/stock" > "$K/stock.json"
compare_report stock
cmp "$K/stock/fhdq.py" "$R36/s.py"
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R36" "$F"/agent_v{24,25,26,27,29}.py

pids=()
(
    python3 -IB -X pycache_prefix="$K/cache" "$G/gates-Codex.py" "$YY" "$K/gates-work" "$D24" > "$K/gates.json"
    compare_report gates
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" matrix "$R36" "$I36" base,room,q,r,s,e,c,qrsec 4 "$D26" > "$K/matrix.json"
    compare_report matrix
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" paired "$R36" "$I36" "$K/paired-work" "$D25" > "$K/paired.json"
    compare_report paired
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W/joint-Codex.py" "$R36" "$I36" > "$K/joint.json"
    compare_report joint
    python3 -IB -X pycache_prefix="$K/cache" "$W36/interaction-Codex.py" "$R36" "$I36" > "$K/interaction.json"
    compare_report interaction
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R36" "$I36" room,q,r,s,e,c,qrsec 4 "$N" > "$K/grid.json"
    compare_report grid
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" replay "$R36" "$I36" qrsec 4 "$D27" "$D26" "$D25" "$D24" > "$K/past.json"
    compare_report past
    python3 -IB -X pycache_prefix="$K/cache" "$W36/checks-Codex.py" preserve "$R36" "$I36" > "$K/preserve.json"
    compare_report preserve
    python3 -IB -X pycache_prefix="$K/cache" "$P/reserve-check-Codex.py" "$R36" "$I36" base,qrsec > "$K/reserve.json"
    compare_report reserve
    python3 -IB -X pycache_prefix="$K/cache" "$P/endpoints-Codex.py" "$R36" "$I36" base,qrsec > "$K/endpoints.json"
    compare_report endpoints
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-panel-Codex.py" "$D" "$YY" > "$K/entry-joint.json"
    compare_report entry-joint
    python3 -IB -X pycache_prefix="$K/cache" "$W36/entry-challenge-Codex.py" "$D" "$YY" > "$K/entry-challenge.json"
    compare_report entry-challenge
    python3 -IB -X pycache_prefix="$K/cache" "$W36/relay-Codex.py" "$R36"/{base,q,r,s,rs,rsec,qrsec}.py > "$K/relay-joint.json"
    compare_report relay-joint
    python3 -IB -X pycache_prefix="$K/cache" "$W36/restart-Codex.py" "$R36"/{base,r,s,rs,qsec,qrsec}.py > "$K/restart-joint.json"
    compare_report restart-joint
    python3 -IB -X pycache_prefix="$K/cache" "$W36/ledger-Codex.py" "$S36"/{base,bounded,ledger}.py "$YY" > "$K/ledger.json"
    compare_report ledger
    mkdir -p "$K/previous"; cp "$X34" "$K/previous/base.py"; python3 -IB -X pycache_prefix="$K/cache" "$W35/relay-Codex.py" "$K/previous/base.py" "$R36"/{v35,q,qrsec}.py > "$K/seller-history.json"
    compare_report seller-history
    python3 -IB -X pycache_prefix="$K/cache" "$W36/sequence-Codex.py" "$R36/base.py" "$YY" > "$K/sequence.json"
    compare_report sequence
) &
pids+=("$!")
(
    python3 -IB -X pycache_prefix="$K/cache" "$W36/choice-trial-Codex.py" "$YY" > "$K/choice-joint.json"
    compare_report choice-joint
    python3 -IB -X pycache_prefix="$K/cache" "$W36/stock-check-Codex.py" "$K/stock/fhdq.py" "$YY" > "$K/stock-check.json"
    compare_report stock-check
    python3 -IB -X pycache_prefix="$K/cache" "$W36/stock-legacy-Codex.py" "$K/stock/base.py" "$YY" > "$K/stock-joint-legacy.json"
    compare_report stock-joint-legacy
    python3 -IB -X pycache_prefix="$K/cache" "$W36/structure-Codex.py" "$R36" "$I36" > "$K/structure.json"
    compare_report structure
    python3 -IB -X pycache_prefix="$K/cache" "$W36/audit-Codex.py" > "$K/audit.json"
    compare_report audit
) &
pids+=("$!")
status=0
for pid in "${pids[@]}"; do wait "$pid" || status=1; done
exit "$status"
