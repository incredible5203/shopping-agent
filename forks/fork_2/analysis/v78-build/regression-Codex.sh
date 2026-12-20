#!/usr/bin/env bash
# Run from private/oro after the v78 trial programs have been prepared.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v78-plan
q=$1
ids=()
bash "$A/v77-plan/selected-Codex.sh" "$q" signal >"$q/groups.log" 2>&1 & ids+=("$!")
bash "$P/extra-Codex.sh" "$q" signal >"$q/extra.log" 2>&1 & ids+=("$!")
python3 -IB "$P/screen-Codex.py" "$q" v77 layout reuse signal >"$q/results.log" 2>&1 & ids+=("$!")
(
 python3 -IB "$P/pottery-Codex.py" "$q" v77 signal chain
 python3 -IB "$P/slack-Codex.py" "$q" v77 signal chain
 python3 -IB "$A/v73-plan/bookbinding-Codex.py" "$q" u72 v77 chain signal >"$q/book-probe.json"
) >"$q/additional.log" 2>&1 & ids+=("$!")
status=0
for id in "${ids[@]}";do wait "$id" || status=1;done
test "$status" = 0
python3 -IB "$P/questions-Codex.py" "$q/review" signal control aqs
