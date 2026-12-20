#!/usr/bin/env bash
set -euo pipefail
q=$1
tasks=()
for arms in 'v82 counts' 'spoken supported' 'singles multiple';do
  python3 -IB forks/fork_2/analysis/v83-plan/products-Codex.py "$q/review" $arms & tasks+=("$!")
done
status=0
for id in "${tasks[@]}";do wait "$id"||status=1;done
test "$status" = 0
