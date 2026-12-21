#!/usr/bin/env bash
set -euo pipefail
A=forks/fork_2/analysis
E=$A/v87-plan
q=$1
pids=()
for mode in shops dialogue weaving fresh numbers;do
    python3 -IB "$A/v91-plan/retention-Codex.py" "$q" "$mode" > "$q/retention-$mode.log" 2>&1 & pids+=("$!")
done
bash "$E/run-edits-Codex.sh" "$q" sender91
python3 -IB "$E/fresh-edit-Codex.py" "$q" sender91
python3 -IB "$A/v91-plan/retention-Codex.py" "$q" edits
for k in "${pids[@]}";do wait "$k";done
