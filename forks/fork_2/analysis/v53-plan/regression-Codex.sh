#!/usr/bin/env bash
# Run from private/oro after the trial generator. All archives are local.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v52-plan
N=$1
J=$N/arms
M=$N/sources.json
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
mkdir -p "$N/controls/arms"
cp "$J/as.py" "$N/controls/arms/"
python3 -IB -c 'import json,sys; p=json.load(open(sys.argv[1]));p["trials"]={k:p["trials"][k] for k in ("base","as")};print(json.dumps(p))' "$M" > "$N/controls/sources.json"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$J" "$N/controls/arms" forks/fork_2/agent_v{24,25,26,27,29}.py
run(){
    local label=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" > "$N/$label.json" 2> "$N/$label.err" || {
        tail -18 "$N/$label.err" >&2
        return 1
    }
    printf 'Completed %s\n' "$label"
}
pids=()
(
  run matrix "$CK" matrix "$J" "$M" base,u52,room,a,s,as 3 "$archives/fork2-v26-2026-12-17/paid"
  run preserve "$CK" preserve "$J" "$M"
) & pids+=("$!")
(
  run replay "$CK" replay "$J" "$M" as 3 "$archives"/fork2-v{29,27,26,25,24}-2026-12-17/paid
) & pids+=("$!")
(
  run retained "$P/controls-Codex.py" "$N/controls"
) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
