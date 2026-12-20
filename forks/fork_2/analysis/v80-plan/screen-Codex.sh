#!/usr/bin/env bash
# Run the complete factorial on one store and transfer to the earlier panels.
set -euo pipefail
q=$1
p=forks/fork_2/analysis/v80-plan/screen-Codex.py
jobs=()
(
  python3 -IB "$p" "$q" counter v79 ftnvp
  mapfile -t variants < <(python3 -IB - "$q" <<'PY'
from pathlib import Path
import runpy
t=runpy.run_path('forks/fork_2/analysis/v80-plan/trials-Codex.py')
for a in t['arms']:
    if a not in ('v79','ftnvp'):print(a)
PY
)
  ids=()
  for ((k=0;k<${#variants[@]};k+=6));do python3 -IB "$p" "$q" counter "${variants[@]:k:6}" & ids+=("$!");done
  status=0
  for i in "${ids[@]}";do wait "$i"||status=1;done
  exit "$status"
) & jobs+=("$!")
for panels in music,receipts bills,continuity awards,camp,cart;do
    python3 -IB "$p" "$q" "$panels" v79 ftnvp & jobs+=("$!")
done
status=0
for id in "${jobs[@]}";do wait "$id"||status=1;done
exit "$status"
