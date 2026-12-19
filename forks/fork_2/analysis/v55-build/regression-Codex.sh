#!/usr/bin/env bash
# Run on a verified installation in private/oro. Only the scratch sources are written.
set -euo pipefail
N=$1
F=forks/fork_2
P=$F/analysis/v55-plan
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
cmp "$F/agent_v54.py" "$N/arms/u54.py"
cmp "$F/dist/agent.py" "$N/arms/ustnr.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$N/arms/ustnr.py"
pids=()
bash "$P/regression-Codex.sh" "$N" & pids+=("$!")
run_probe office stores "$N" office u54 d u s t n r a h b stn dstn dstnr ustn ustnr & pids+=("$!")
run_probe cart stores "$N" cart u54 d a u dstn dstnr ustn ustnr & pids+=("$!")
run_probe garden stores "$N" garden u54 d s t n r stn dstn dstnr ustn ustnr u j & pids+=("$!")
run_probe travel stores "$N" travel u54 d u s t n r h a stn ds dstn dstnr ustn ustnr j & pids+=("$!")
run_probe guards guards "$N" u54 d u s t n r g a h stn dstn dstnr ustn ustnr un & pids+=("$!")
(
    for key in paths prices limits continuity; do run_probe "$key" "$key" "$N"; done
) & pids+=("$!")
status=0
for id in "${pids[@]}"; do wait "$id" || status=1; done
test "$status" = 0
for key in matrix preserve controls replay;do cmp "$N/$key.json" "$P/$key-Codex.json";done
run_probe audit audit
cmp "$F/dist/agent.py" "$N/arms/ustnr.py"
echo 'Verified all fifteen source, audit and regression reports.'
