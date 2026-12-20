#!/usr/bin/env bash
set -euo pipefail
q=$1
j=forks/fork_2/analysis/v80-plan
ids=()
for arms in 'v79 parse' 'reconcile unanswered' 'together guarded paired';do
  python3 -IB "$j/basket-Codex.py" "$q/review" $arms & ids+=("$!")
done
status=0
for id in "${ids[@]}";do wait "$id"||status=1;done
exit "$status"
