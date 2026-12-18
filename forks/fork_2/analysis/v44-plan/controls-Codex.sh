#!/usr/bin/env bash
# From private/oro. Only disposable working files and offline archived requests.
set -euo pipefail
A=forks/fork_2/analysis
Y=$A/v44-plan
OLD=$A/v40-plan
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
cp forks/fork_2/agent_v39.py "$N/u39.py"
cp forks/fork_2/agent_v40.py "$N/u40.py"
python3 -IB - "$M" > "$N/selected.json" <<'PY'
import json,sys
m=json.load(open(sys.argv[1]))
m["trials"]={k:v for k,v in m["trials"].items() if k in ("base","u43","room","n","c","q","nc","nq","cq","ncq")}
print(json.dumps(m))
PY
pids=()
(
    run grid "$CK" replay "$J" "$M" u43,ncq 3 "$archives"/fork2-v29-2026-12-17/paid
    run past "$CK" replay "$J" "$M" ncq 4 "$archives"/fork2-v{27,26,25,24}-2026-12-17/paid
) &
pids+=("$!")
(
    run matrix "$CK" matrix "$J" "$M" base,u43,ncq 3 "$archives"/fork2-v26-2026-12-17/paid
    run reserve "$A/v29-plan/reserve-check-Codex.py" "$J" "$M" base,u43,ncq
    run endpoints "$A/v29-plan/endpoints-Codex.py" "$J" "$M" base,u43,ncq
    run preserve "$CK" preserve "$J" "$M"
) &
pids+=("$!")
(
    run grants "$OLD/sequence-Codex.py" "$N/u39.py" "$N/u40.py" "$J"/{u43,room,n,c,q,nc,nq,cq,ncq}.py
    run unseen "$OLD/unseen-Codex.py" "$N/u39.py" "$N/u40.py" "$J"/{u43,room,n,c,q,nc,nq,cq,ncq}.py
    run interaction "$A/v36-plan/interaction-Codex.py" "$J" "$N/selected.json"
    run public-entry "$A/v36-plan/entry-panel-Codex.py" "$J/base.py" "$J/ncq.py"
    run extra "$A/v36-plan/entry-challenge-Codex.py" "$J/base.py" "$J/ncq.py"
) &
pids+=("$!")
(
    run build "$CK" build "$J" "$M"
) &
pids+=("$!")
(
    run paired "$CK" paired "$J" "$M" "$N/paired-data" "$archives"/fork2-v25-2026-12-17/paid
    run union "$Y/union-Codex.py" "$J" "$M" "$N/paired.json" "$archives"/fork2-v25-2026-12-17/paid
) &
pids+=("$!")
status=0
for id in "${pids[@]}"; do wait "$id" || status=1; done
exit "$status"
