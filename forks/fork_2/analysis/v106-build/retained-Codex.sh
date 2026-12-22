#!/usr/bin/env bash
set -euo pipefail
A=forks/fork_2/analysis
q=$1
h=$q/retained-basket106
ref=$2
d=$q/history-driver
pids=()
for jobs in 'build' 'stores' 'contacts' 'supplies woodwork' 'histories' 'bookbinding darkroom';do
 bash "$A/v74-plan/retain-Codex.sh" "$h" basket106 $jobs > "$q/$jobs.log" 2>&1 & pids+=("$!")
done
python3 -IB "$d/history.py" "$h" basket106 "$d" > "$h/history.log" 2>&1 & pids+=("$!")
(python3 -IB "$q/recorded.py" "$h/arms/basket106.py" "${ARCHIVES:-../../local-runs}/fork2-v29-2026-12-17/paid" > "$h/recorded.json" 2>"$h/recorded.err" && echo recorded >> "$h/ok") & pids+=("$!")
(python3 -IB "$d/dependencies-Codex.py" "$h" "$ref" > "$h/dependencies.json" 2> "$h/dependencies.err" && echo dependencies >> "$h/ok") & pids+=("$!")
(bash "$A/v74-plan/retain-Codex.sh" "$h" basket106 team && python3 -IB "$A/v106-build/compat-Codex.py" "$h" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" && echo gates >> "$h/ok") > "$q/compat.log" 2>&1 & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id"||status=1;done
cat "$h/ok" "$h/history.log"
exit "$status"
