#!/usr/bin/env bash
# Launch only against frozen v58. The candidate programs remain in a temporary folder.
set -euo pipefail
P=$(dirname "$0")
N=$1
mkdir -p "$N"
run_test(){
    local label=$1 script=$2
    shift 2
    python3 -IB -X pycache_prefix="$N/cache" "$P/$script-Codex.py" "$@" > "$N/$label.json" 2> "$N/$label.err" || {
        tail -16 "$N/$label.err" >&2
        return 1
    }
    echo "Completed $label"
}
if test ! -d "$N/arms";then run_test sources trials "$N/arms";fi
cmp "$N/arms/u58.py" forks/fork_2/agent_v58.py
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$N/arms"
arms=(u58 flat v d vd p vp dp vdp a avd w wp z n pn vdpn)
pids=()
run_test outdoor outdoor "$N" "${arms[@]}" & pids+=("$!")
run_test experiments experiments "$N" "${arms[@]}" & pids+=("$!")
run_test cart cart & pids+=("$!")
rc=0
for id in "${pids[@]}";do wait "$id" || rc=1;done
test "$rc" = 0
run_test trace trace "$N" u58 v vd p vdp vdpn w z
