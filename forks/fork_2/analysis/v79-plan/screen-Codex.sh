#!/usr/bin/env bash
set -euo pipefail
p=forks/fork_2/analysis/v79-plan/screen-Codex.py
q=$1
python3 -IB "$p" "$q" v78
ids=()
for arms in 'nrac rac nrc' 'nr na nc' 'ac ra rc' 'n r a' 'cap nra nac' 'sticky anyterm layout';do
    python3 -IB "$p" "$q" $arms & ids+=("$!")
done
status=0
for id in "${ids[@]}";do wait "$id" || status=1;done
exit "$status"
