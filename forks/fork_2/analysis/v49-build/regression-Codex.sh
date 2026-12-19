#!/usr/bin/env bash
# Run from private/oro with the installed v49 source and distribution.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
W=$A/v49-plan
Q=$A/v47-plan
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
N=${1:-$(mktemp -d)}
mkdir -p "$N"
J=$N/arms
M=$N/sources.json
run(){
    local label=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" > "$N/$label.json" 2> "$N/$label.err"
    echo "Completed $label"
}
if ! test -d "$J";then run sources "$W/trials-Codex.py" "$J" cyp;fi
cmp "$M" "$W/sources-Codex.json"
cmp "$F/agent_v48.py" "$J/u48.py"
cmp "$F/agent.py" "$J/cyp.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$J/cyp.py"
pids=()
run gates "$A/v28-plan/gates-Codex.py" "$F/dist/agent.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid" & pids+=("$!")
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$J" "$F"/agent_v{24,25,26,27,29}.py
(
  bash "$W/archives-Codex.sh" "$N"
  run editing "$W/editing-Codex.py" "$N"
) & pids+=("$!")
(
  run study "$W/trials-Codex.py" "$N/study" dnfo --study
  run dispatch "$W/compare-Codex.py" "$J" "$M" independent,new,delay,entry,additional,opening all
  run challenge "$W/challenge-Codex.py" "$N"
  run amounts "$W/amounts-Codex.py" "$N"
  run limits "$W/limits-Codex.py" "$N"
  run previous "$W/compare-Codex.py" "$J" "$M" store,trace,fresh,delivery,extra,product,boundary all
) & pids+=("$!")
(
  run matrix "$CK" matrix "$J" "$M" base,u48,room,c,y,p,cyp 4 "$archives/fork2-v26-2026-12-17/paid"
  for panel in prior fresh rechecked preference;do
    run "$panel" "$W/history-Codex.py" "$J" "$M" "$panel"
  done
) & pids+=("$!")
(
  run links "$W/trace-Codex.py" "$J" "$M" --map
  run trace "$W/trace-Codex.py" "$J" "$M"
  run separate "$W/separate-Codex.py" "$N"
  run transfer "$Q/transfer-Codex.py" "$J/cyp.py" "$M" "$Q/extract-Codex.json" "$Q/proof-Codex.json"
  run audit "$W/audit-Codex.py"
) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for name in audit amounts challenge dispatch editing endpoints fresh gates grants grid interaction limits links matrix past preference preserve previous prior rechecked reserve separate sources study trace transfer unseen;do
    cmp "$W/$name-Codex.json" "$N/$name.json"
done
cmp "$J/cyp.py" "$F/dist/agent.py"
cmp "$J/cyp.py" "$F/agent.py"
echo 'Verified 27 reports on the installed distribution.'
