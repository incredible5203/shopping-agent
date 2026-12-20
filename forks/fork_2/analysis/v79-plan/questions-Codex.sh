#!/usr/bin/env bash
set -euo pipefail
q=$1
p=forks/fork_2/analysis/v79-plan/quantity-Codex.py
shift
jobs=()
for arm in "$@";do
    python3 -IB "$p" "$q/review" "$arm" >"$q/$arm.json" 2>"$q/$arm.log" & jobs+=("$!")
done
status=0
for job in "${jobs[@]}";do wait "$job"||status=1;done
exit "$status"
