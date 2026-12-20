#!/usr/bin/env bash
# Run only in the temporary comparison directory.
set -euo pipefail
A=forks/fork_2/analysis
V=$A/v84-plan
Q=$A/v82-plan
M=$A/v83-plan
q=$1
arm=$2
tasks=()
for n in workshop contacts aliases budget promises phrasing boundary;do
    python3 -IB "$Q/$n-Codex.py" "$q" "$arm" >"$q/$n.log" 2>&1 & tasks+=("$!")
done
python3 -IB "$A/v82-build/aquatics-Codex.py" "$q" "$arm" >"$q/aquatics.log" 2>&1 & tasks+=("$!")
python3 -IB "$M/sequence-Codex.py" "$q" "$arm" >"$q/sequence.log" 2>&1 & tasks+=("$!")
python3 -IB "$A/v83-build/tins-Codex.py" "$q" "$arm" >"$q/tins.log" 2>&1 & tasks+=("$!")
bash "$Q/compare-Codex.sh" "$q" "$arm" >"$q/primary.log" 2>&1 & tasks+=("$!")
status=0
for id in "${tasks[@]}";do wait "$id"||status=1;done
test "$status" = 0
