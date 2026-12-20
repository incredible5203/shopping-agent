#!/usr/bin/env bash
# Compare store effects before the broader regression. Run from private/oro.
set -euo pipefail
J=forks/fork_2/analysis/v78-plan
q=$1
python3 -IB "$J/screen-Codex.py" "$q" v77
pids=()
for arms in 'pair layout' 'chain reuse' 'stop broad weak' 'hold blanket' 'union words' 'last signal final'; do
    python3 -IB "$J/screen-Codex.py" "$q" $arms & pids+=("$!")
done
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
exit "$status"
