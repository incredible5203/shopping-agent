#!/usr/bin/env bash
set -euo pipefail
A=forks/fork_2/analysis
E=$A/v87-plan
q=$1
pids=()
for mode in shops dialogue weaving fresh numbers;do
    python3 -IB "$A/v94-dependencies/retention-Codex.py" "$q" "$mode" > "$q/retention-$mode.log" 2>&1 & pids+=("$!")
done
bash "$E/run-edits-Codex.sh" "$q" linked94
python3 -IB "$E/fresh-edit-Codex.py" "$q" linked94
python3 -IB "$A/v94-dependencies/retention-Codex.py" "$q" edits
for k in "${pids[@]}";do wait "$k";done
