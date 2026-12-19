#!/usr/bin/env bash
# Run from private/oro with the installed v50 source and distribution.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
W=$A/v50-plan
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
if ! test -d "$J";then run sources "$W/trials-Codex.py" "$J" gp;fi
cmp "$M" "$W/sources-Codex.json"
cmp "$F/agent_v49.py" "$J/u49.py"
cmp "$F/agent.py" "$J/gp.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$J/gp.py"
pids=()
run gates "$A/v28-plan/gates-Codex.py" "$F/dist/agent.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid" & pids+=("$!")
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$J" "$F"/agent_v{24,25,26,27,29}.py
bash "$W/archives-Codex.sh" "$N" & pids+=("$!")
(
  run matrix "$CK" matrix "$J" "$M" base,u49,room,g,p,gp 4 "$archives/fork2-v26-2026-12-17/paid"
  for panel in prior fresh rechecked preference;do
    run "$panel" "$W/history-Codex.py" "$J" "$M" "$panel"
  done
) & pids+=("$!")
(
  run clauses "$W/clauses-Codex.py" "$N"
  run contact "$W/contact-Codex.py" "$N"
  run duty "$W/contact-Codex.py" "$N" --duty
  run entry "$W/entry-Codex.py" "$N"
  run replies "$W/replies-Codex.py" "$N" --cross
  mkdir -p "$N/wide" "$N/mid"
  run wide-sources "$W/trials-Codex.py" "$N/wide/arms" ns
  run mid-sources "$W/trials-Codex.py" "$N/mid/arms" bs
  for k in wide mid;do
      cmp "$N/$k-sources.json" "$W/$k-sources-Codex.json"
      cp "$N/$k-sources.json" "$N/$k/sources.json"
      cp "$W/$k-entry-Codex.json" "$N/$k/entry.json"
  done
  cp "$W/mid-replies-Codex.json" "$N/mid/replies.json"
  run route "$W/route-Codex.py" "$N/wide" "$N/mid" "$N"
) & pids+=("$!")
(
  run dispatch "$W/compare-Codex.py" "$N" independent,new,delay,entry,additional,opening,challenge all
  run focused "$W/compare-Codex.py" "$N" amounts,limits,extra_limits,installed all
  run contrast "$W/contrast-Codex.py" "$N"
  run previous "$W/compare-Codex.py" "$N" store,trace,fresh,delivery,extra,product,boundary all
) & pids+=("$!")
(
  run links "$W/paths-Codex.py" "$N" --map
  run trace "$W/paths-Codex.py" "$N"
  run separate "$W/separate-Codex.py" "$N"
  run transfer "$Q/transfer-Codex.py" "$J/gp.py" "$M" "$Q/extract-Codex.json" "$Q/proof-Codex.json"
  run audit "$W/audit-Codex.py"
) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for name in audit clauses contact contrast dispatch duty endpoints entry focused fresh gates grants grid interaction links matrix past preference preserve previous prior rechecked replies reserve route separate sources trace transfer unseen;do cmp "$N/$name.json" "$W/$name-Codex.json";done
cmp "$J/gp.py" "$F/dist/agent.py"
cmp "$J/gp.py" "$F/agent.py"
echo 'Verified 30 reports on the installed distribution.'
