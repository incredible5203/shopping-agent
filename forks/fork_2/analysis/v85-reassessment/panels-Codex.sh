#!/usr/bin/env bash
set -euo pipefail
d=forks/fork_2/analysis/v85-reassessment
q=$1
pids=()
for k in 'refusal,journals,dialogue' 'contracts,terms,recipient,trace' 'medals,ribbons' 'garden,objects,edges' 'cancellation,continuation,slice,evidence,stages';do
    python3 -IB "$d/compare-Codex.py" "$q" "$2" "$k" > "$q/$k.log" 2>&1 & pids+=("$!")
done
status=0
for id in "${pids[@]}"; do wait "$id" || status=1;done
exit "$status"
