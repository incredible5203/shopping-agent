#!/usr/bin/env bash
# From private/oro. Run after generating trial sources.
set -euo pipefail
A=forks/fork_2/analysis
P=${2:-$A/v54-plan}
N=$1
J=$N/arms
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
cmp "$J/u53.py" forks/fork_2/agent_v53.py
python3 -IB -c 'import json,sys;r=json.load(open(sys.argv[1]));r["selected"]="pf";print(json.dumps(r))' "$N/sources.json" > "$N/pf-comparison.json"
M=$N/pf-comparison.json
run_study(){
    local label=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" >"$N/$label.json" 2>"$N/$label.err" || {
        tail -16 "$N/$label.err" >&2
        return 1
    }
    printf 'Completed %s\n' "$label"
}
pids=()
run_study pf-controls "$P/controls-Codex.py" "$N" pf & pids+=("$!")
run_study pf-preserve "$CK" preserve "$J" "$M" & pids+=("$!")
run_study pf-replay "$CK" replay "$J" "$M" pf 4 "$archives"/fork2-v{29,27,26,25,24}-2026-12-17/paid & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
