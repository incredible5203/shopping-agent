#!/usr/bin/env bash
# Run on a verified installation in private/oro. Only the scratch sources are written.
set -euo pipefail
N=$1
F=forks/fork_2
P=$F/analysis/v58-plan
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
cmp "$F/agent_v57.py" "$N/arms/u57.py"
cmp "$F/dist/agent.py" "$N/arms/bct.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$N/arms/bct.py"
pids=()
bash "$P/regression-Codex.sh" "$N" "$P" bct & pids+=("$!")
archives=${ARCHIVES:-../../local-runs}
run_probe recorded recorded "$N/arms/bct.py" "$archives/fork2-v29-2026-12-17/paid" & pids+=("$!")
run_probe wide-controls controls "$N" abct & pids+=("$!")
(run_probe keep keep "$N" bct; run_probe legacy legacy "$N" bct) & pids+=("$!")
run_probe capacity capacity "$N" & pids+=("$!")
for key in bills dialogue;do
    run_probe "$key" "$key" "$N" u57 a b c t ab ac bc bt ct abc abct bct & pids+=("$!")
done
run_probe paths paths "$N" u57 t bc abct bct & pids+=("$!")
run_probe boundaries boundaries "$N" u57 a b t ab c abt abct bct & pids+=("$!")
run_probe reserve reserve "$N" u57 a b c abct bct & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for key in matrix preserve controls replay;do cmp "$N/$key.json" "$P/$key-Codex.json";done
run_probe causes causes "$N" u57 abct bct
run_probe audit audit
cmp "$F/dist/agent.py" "$N/arms/bct.py"
echo 'Verified all seventeen source, audit and regression reports.'
