#!/usr/bin/env bash
set -euo pipefail
q=$1
N=forks/fork_2/analysis/v86-plan
D=forks/fork_2/analysis/v85-reassessment
pids=()
for k in shop more blind envelope;do
    python3 -IB "$N/$k-stop-Codex.py" "$q" control attributed > "$q/$k-run.log" 2>&1 & pids+=("$!")
done
python3 -IB "$N/coverage-Codex.py" "$q" explicit control attributed > "$q/explicit.log" 2>&1 & pids+=("$!")
python3 -IB "$N/after-freeze-Codex.py" "$q" > "$q/wax.log" 2>&1 & pids+=("$!")
python3 -IB "$N/repeat-stop-Codex.py" "$q" attributed > "$q/prior.log" 2>&1 & pids+=("$!")
python3 -IB "$D/shop-Codex.py" "$q" control attributed > "$q/delta.log" 2>&1 & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id"||status=1;done
test "$status" = 0
python3 -IB "$N/compare-stop-Codex.py" "$q" attributed > "$q/count.log"
cmp "$N/after-freeze-Codex.json.xz" "$q/after-freeze-Codex.json.xz"
