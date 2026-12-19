#!/usr/bin/env bash
# Run on a verified installation in private/oro. Only the scratch sources are written.
set -euo pipefail
N=$1
F=forks/fork_2
P=$F/analysis/v57-plan
mkdir -p "$N"
run_probe(){
    local label=$1 script=$2
    shift 2
    python3 -IB -X pycache_prefix="$N/cache" "$P/$script-Codex.py" "$@" >"$N/$label.json" 2>"$N/$label.err" || {
        tail -14 "$N/$label.err" >&2
        return 1
    }
    cmp "$N/$label.json" "$P/$label-Codex.json"
    echo "Matched $label"
}
if test ! -d "$N/arms";then run_probe sources trials "$N/arms";fi
cmp "$P/sources-Codex.json" "$N/sources.json"
cmp "$F/agent_v56.py" "$N/arms/u56.py"
cmp "$F/dist/agent.py" "$N/arms/kp.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$N/arms/kp.py"
pids=()
bash "$P/regression-Codex.sh" "$N" & pids+=("$!")
archives=${ARCHIVES:-../../local-runs}
run_probe recorded recorded "$N/arms/kp.py" "$archives/fork2-v29-2026-12-17/paid" & pids+=("$!")
run_probe stores stores "$N" u56 k p kp n kpn x kpx l & pids+=("$!")
(
    for key in trace reading keep rights clauses refresh waiver revisions; do run_probe "$key" "$key" "$N"; done
) & pids+=("$!")
run_probe products products "$N" u56 n h d m mn kp kpn kpmn a kpna & pids+=("$!")
run_probe cross cross "$N" u56 k p kp n kn pn kpn h d m mn kpmn x kpx l & pids+=("$!")
status=0
for id in "${pids[@]}"; do wait "$id" || status=1; done
test "$status" = 0
for key in matrix preserve controls replay;do cmp "$N/$key.json" "$P/$key-Codex.json";done
run_probe audit audit
cmp "$F/dist/agent.py" "$N/arms/kp.py"
echo 'Verified all eighteen source, audit and regression reports.'
