#!/usr/bin/env bash
# Run on a verified installation in private/oro. Only the scratch sources are written.
set -euo pipefail
N=$1
F=forks/fork_2
P=$F/analysis/v56-plan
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
cmp "$F/agent_v55.py" "$N/arms/u55.py"
cmp "$F/dist/agent.py" "$N/arms/c.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$N/arms/c.py"
pids=()
bash "$P/regression-Codex.sh" "$N" & pids+=("$!")
archives=${ARCHIVES:-../../local-runs}
(
    run_probe recorded recorded "$N/arms/u55.py" "$archives/fork2-v29-2026-12-17/paid"
    run_probe c-recorded recorded "$N/arms/c.py" "$archives/fork2-v29-2026-12-17/paid"
) & pids+=("$!")
run_probe mixed mixed "$N" u55 p n pn c cp q cq & pids+=("$!")
run_probe stores stores "$N" u55 c & pids+=("$!")
(
    for key in decisions transfer continuity fallback brief align;do run_probe "$key" "$key" "$N";done
) & pids+=("$!")
status=0
for id in "${pids[@]}"; do wait "$id" || status=1; done
test "$status" = 0
for key in matrix preserve controls replay;do cmp "$N/$key.json" "$P/$key-Codex.json";done
run_probe audit audit
cmp "$F/dist/agent.py" "$N/arms/c.py"
echo 'Verified all sixteen source, audit and regression reports.'
