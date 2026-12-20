#!/usr/bin/env bash
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v82-plan
q=$1
tasks=()
for name in workshop contacts;do
   python3 -IB "$J/$name-Codex.py" "$q" v81 local opaque faspkrow faspkow block trust settled reads verified channels scoped pair >"$q/$name.log" 2>&1 & tasks+=("$!")
done
python3 -IB "$J/interaction-Codex.py" "$q" >"$q/interaction.log" 2>&1 & tasks+=("$!")
python3 -IB "$J/budget-Codex.py" "$q" v81 faspkrow faspkow settled reads verified channels scoped pair >"$q/budget.log" 2>&1 & tasks+=("$!")
python3 -IB "$J/aliases-Codex.py" "$q" v81 settled verified channels scoped pair >"$q/aliases.log" 2>&1 & tasks+=("$!")
python3 -IB "$J/phrasing-Codex.py" "$q" v81 verified scoped pair >"$q/phrasing.log" 2>&1 & tasks+=("$!")
python3 -IB "$J/boundary-Codex.py" "$q" v81 scoped >"$q/boundary.log" 2>&1 & tasks+=("$!")
python3 -IB "$J/promises-Codex.py" "$q" v81 scoped verified pair k >"$q/promises.log" 2>&1 & tasks+=("$!")
status=0
for id in "${tasks[@]}";do wait "$id"||status=1;done
test "$status" = 0
