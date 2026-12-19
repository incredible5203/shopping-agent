#!/usr/bin/env bash
# From private/oro with the checked distribution and a clean verification folder.
set -euo pipefail
N=$1
F=forks/fork_2
A=$F/analysis
P=$A/v53-plan
mkdir -p "$N"
run_panel(){
    local key=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" >"$N/$key.json" 2>"$N/$key.err" || {
        tail -20 "$N/$key.err" >&2
        return 1
    }
    cmp "$N/$key.json" "$P/$key-Codex.json"
    echo "Verified $key"
}
run_panel sources "$P/trials-Codex.py" "$N/arms"
cmp "$F/agent_v52.py" "$N/arms/u52.py"
cmp "$F/dist/agent.py" "$N/arms/as.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$N/arms/as.py"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$N/arms"
pids=()
(
  bash "$P/regression-Codex.sh" "$N"
  run_panel compare "$P/compare-Codex.py" "$N"
) & pids+=("$!")
(
  run_panel terms "$P/terms-Codex.py" "$N" u52 as s ap p a room
  for k in dimensions authority cart restart paths;do run_panel "$k" "$P/$k-Codex.py" "$N";done
) & pids+=("$!")
(
  for k in questions sequence confirm;do run_panel "$k" "$P/$k-Codex.py" "$N";done
  run_panel audit "$P/audit-Codex.py"
) & pids+=("$!")
result=0
for id in "${pids[@]}";do wait "$id" || result=1;done
test "$result" = 0
cmp "$F/dist/agent.py" "$N/arms/as.py"
echo 'Verified all twelve source, trial and regression reports.'
