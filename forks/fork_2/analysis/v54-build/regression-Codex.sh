#!/usr/bin/env bash
# Run in private/oro. Reuse an arms directory only after verifying the complete manifest.
set -euo pipefail
N=$1
F=forks/fork_2
P=$F/analysis/v54-plan
mkdir -p "$N"
run_panel(){
    local key=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" >"$N/$key.json" 2>"$N/$key.err" || {
        tail -18 "$N/$key.err" >&2
        return 1
    }
    cmp "$N/$key.json" "$P/$key-Codex.json"
    echo "Verified $key"
}
if test ! -d "$N/arms";then run_panel sources "$P/trials-Codex.py" "$N/arms";fi
cmp "$P/sources-Codex.json" "$N/sources.json"
cmp "$F/agent_v53.py" "$N/arms/u53.py"
cmp "$F/dist/agent.py" "$N/arms/pf.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$N/arms/pf.py"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$N/arms"
pids=()
bash "$P/regression-Codex.sh" "$N" & pids+=("$!")
bash "$P/subset-Codex.sh" "$N" & pids+=("$!")
(
    run_panel transfer "$P/transfer-Codex.py" "$N"
    run_panel operations "$P/operations-Codex.py" "$N"
) & pids+=("$!")
(
    run_panel shops "$P/shops-Codex.py" "$N" u53 wpc wpce w p wp we wpe wc wce wt e room b pc
    run_panel final-shops "$P/shops-Codex.py" "$N" u53 wpcef wpef pf pcf wpf f
    for key in edges paths reasons cross;do run_panel "$key" "$P/$key-Codex.py" "$N";done
) & pids+=("$!")
run_panel controls "$P/controls-Codex.py" "$N" & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for key in matrix preserve replay pf-preserve pf-replay pf-controls;do cmp "$N/$key.json" "$P/$key-Codex.json";done
run_panel audit "$P/audit-Codex.py" --arms "$N/arms"
cmp "$F/dist/agent.py" "$N/arms/pf.py"
echo 'Verified all seventeen source, store and regression reports.'
