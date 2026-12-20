#!/usr/bin/env bash
# From private/oro, with a fresh generated candidate and the original local archives.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v74-plan
M=$A/v76-build
arm=$2
root=$1
pids=()
for jobs in 'stores' 'histories' 'contacts supplies' 'dependencies' 'bookbinding woodwork darkroom' 'gates' 'team' 'build';do
    bash "$D/retain-Codex.sh" "$root" "$arm" $jobs & pids+=("$!")
done
python3 -IB "$D/history-Codex.py" "$root" "$arm" >"$root/history.log" 2>&1 & pids+=("$!")
python3 -IB "$M/recorded-Codex.py" "$root/arms/$arm.py" "${ARCHIVES:-../../local-runs}/fork2-v29-2026-12-17/paid" > "$root/recorded.json" 2>"$root/recorded.err"
echo recorded >> "$root/ok"
for pid in "${pids[@]}";do wait "$pid";done
cat "$root/ok" "$root/history.log"
