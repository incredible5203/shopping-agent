#!/usr/bin/env bash
set -euo pipefail
d=forks/fork_2/analysis/v85-reassessment
q=$1
arms=("$q"/arms/{v84,priced,plain,drop,verbs,both,price,pricedrop,priceverbs,joint}.py)
for k in directions transitions withdrawals; do
    python3 -IB "$d/$k-Codex.py" "${arms[@]}" > "$q/$k.txt"
done
python3 -IB "$d/redelivery-Codex.py" "$q"/arms/{v84,drop,joint,pricedrop,flush}.py > "$q/repeat.txt"
python3 -IB "$d/baskets-Codex.py" base="$q/arms/v84.py" base="$q/arms/pricedrop.py" veto="$q/arms/veto.py" advice="$q/arms/advice.py" > "$q/baskets.txt"
