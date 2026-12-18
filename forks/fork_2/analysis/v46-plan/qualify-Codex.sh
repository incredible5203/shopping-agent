#!/usr/bin/env bash
# Run from private/oro. Only offline archives, mock stores and temporary sources.
set -euo pipefail
A=forks/fork_2/analysis
E=$A/v46-plan
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
N=$1
J=$N/arms
M=$N/sources.json
py(){ python3 -IB -X pycache_prefix="$N/cache" "$@"; }
run(){
    local label=$1
    shift
    py "$@" > "$N/$label.json" 2> "$N/$label.err"
    printf 'Completed %s\n' "$label"
}
pids=()
(
    run grid "$CK" replay "$J" "$M" u45,jkh 3 "$archives"/fork2-v29-2026-12-17/paid
    run past "$CK" replay "$J" "$M" jkh 4 "$archives"/fork2-v{27,26,25,24}-2026-12-17/paid
) & pids+=("$!")
(
    run matrix "$CK" matrix "$J" "$M" base,u45,jkh 3 "$archives"/fork2-v26-2026-12-17/paid
    run reserve "$A/v29-plan/reserve-check-Codex.py" "$J" "$M" base,u45,jkh
    run endpoints "$A/v29-plan/endpoints-Codex.py" "$J" "$M" base,u45,jkh
    run preserve "$CK" preserve "$J" "$M"
) & pids+=("$!")
(
    cp forks/fork_2/agent_v39.py "$N/u39.py"
    cp forks/fork_2/agent_v40.py "$N/u40.py"
    run grants "$A/v40-plan/sequence-Codex.py" "$N/u39.py" "$N/u40.py" "$J"/{u45,j,k,h,jkh}.py
    run unseen "$A/v40-plan/unseen-Codex.py" "$N/u39.py" "$N/u40.py" "$J"/{u45,j,k,h,jkh}.py
    run interaction "$A/v36-plan/interaction-Codex.py" "$J" "$M"
) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
exit "$status"
