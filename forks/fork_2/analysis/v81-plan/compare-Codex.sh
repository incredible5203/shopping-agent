#!/usr/bin/env bash
# Use a fresh directory, the frozen agent and the verified local simulator.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v81-plan
q=$1
a=$2
tasks=()
bash "$A/v79-plan/selected-Codex.sh" "$q" "$a" >"$q/groups-main.log" 2>&1 & tasks+=("$!")
bash "$J/screen-Codex.sh" "$q" "$a" >"$q/screen.log" 2>&1 & tasks+=("$!")
bash "$J/products-Codex.sh" "$q" >"$q/products.log" 2>&1 & tasks+=("$!")
status=0
for id in "${tasks[@]}";do wait "$id"||status=1;done
test "$status" = 0
python3 -IB "$J/pairs-Codex.py" "$q" "$a"
