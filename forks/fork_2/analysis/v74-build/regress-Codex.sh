#!/usr/bin/env bash
# From private/oro, with a fresh generated candidate and the original local archives.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v74-plan
T=$A/v74-build
root=$1
pids=()
for jobs in 'stores' 'histories' 'contacts supplies' 'dependencies' 'bookbinding woodwork darkroom' 'gates' 'team' 'build';do
    bash "$D/retain-Codex.sh" "$root" k $jobs & pids+=("$!")
done
python3 -IB "$D/history-Codex.py" "$root" k >"$root/history.log" 2>&1 & pids+=("$!")
python3 -IB "$T/archived-Codex.py" "$root/arms/k.py" "${ARCHIVES:-../../local-runs}/fork2-v29-2026-12-17/paid" > "$root/recorded.json" 2>"$root/recorded.err"
echo recorded >> "$root/ok"
for pid in "${pids[@]}";do wait "$pid";done
cat "$root/ok" "$root/history.log"
