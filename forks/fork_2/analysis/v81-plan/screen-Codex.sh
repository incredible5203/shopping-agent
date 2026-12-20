#!/usr/bin/env bash
# Independent isolated, alternating and interacting tests.
set -euo pipefail
q=$1
arm=$2
j=forks/fork_2/analysis/v81-plan
tasks=()
(
  python3 -IB "$j/studio-Codex.py" "$q" v80 "$arm"
  mapfile -t variants < <(python3 -IB - "$j" "$arm" <<'PY'
import sys,runpy
for t in runpy.run_path(sys.argv[1]+'/trials-Codex.py')['arms']:
    if t not in ('v80',sys.argv[2]):print(t)
PY
)
  ids=()
  for ((k=0;k<${#variants[@]};k+=12));do python3 -IB "$j/studio-Codex.py" "$q" "${variants[@]:k:12}" & ids+=("$!");done
  status=0
  for i in "${ids[@]}";do wait "$i"||status=1;done
  exit "$status"
) >"$q/studio.log" 2>&1 & tasks+=("$!")
for panels in wide,language packs lighting counter,bounds music,receipts bills,continuity awards,camp,cart;do
    args=("$arm")
    case $panels in
       wide*) args=(v80 "$arm" b s bs loose block);;
       packs) args=(v80 "$arm" b s bs);;
       lighting) args=(v80 "$arm" bs);;
    esac
    python3 -IB "$j/screen-Codex.py" "$q" "$panels" "${args[@]}" & tasks+=("$!")
done
status=0
for id in "${tasks[@]}";do wait "$id"||status=1;done
exit "$status"
