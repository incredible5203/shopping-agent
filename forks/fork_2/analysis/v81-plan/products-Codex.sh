#!/usr/bin/env bash
set -euo pipefail
q=$1
j=forks/fork_2/analysis/v81-plan
ids=()
for arms in 'v80 counts' 'spoken supported' 'singles multiple joint';do
  python3 -IB "$j/products-Codex.py" "$q/review" $arms & ids+=("$!")
done
status=0
for id in "${ids[@]}";do wait "$id"||status=1;done
test "$status" = 0
python3 -IB "$j/evidence-Codex.py" "$q"
