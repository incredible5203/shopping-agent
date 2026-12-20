#!/usr/bin/env bash
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v82-plan
q=$1
a=$2
tasks=()
bash "$A/v79-plan/selected-Codex.sh" "$q" "$a" >"$q/groups-main.log" 2>&1 & tasks+=("$!")
for panels in wide,language,syntax packs,lighting counter,bounds music,receipts bills,continuity awards,camp,cart frames,frames2 repairs,repairs2;do
  python3 -IB "$J/screen-Codex.py" "$q" "$panels" "$a" > "$q/$panels.log" 2>&1 & tasks+=("$!")
done
status=0
for id in "${tasks[@]}";do wait "$id"||status=1;done
test "$status" = 0
