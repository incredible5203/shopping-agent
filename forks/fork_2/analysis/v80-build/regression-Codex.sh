#!/usr/bin/env bash
# Fresh store actions and separate mixed diagnostics on the pinned sources.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v80-plan
q=$1
tasks=()
bash "$A/v79-plan/selected-Codex.sh" "$q" ftnvp >"$q/selected.log" 2>&1 & tasks+=("$!")
bash "$P/screen-Codex.sh" "$q" >"$q/screen.log" 2>&1 & tasks+=("$!")
python3 -IB "$P/boundaries-Codex.py" "$q" v79 ftnvp replace >"$q/bounds.log" 2>&1 & tasks+=("$!")
(
    bash "$P/basket-Codex.sh" "$q"
    python3 -IB "$P/traces-Codex.py" "$q/review"
    python3 -IB "$P/details-Codex.py" "$q/review" >"$q/disclosures.json"
    python3 -IB "$P/schema-Codex.py" "$q" v79 parse reconcile ftnvp >"$q/schema.json"
    python3 -IB "$P/facts-Codex.py" "$q" >"$q/facts.json"
) >"$q/diagnostics.log" 2>&1 & tasks+=("$!")
status=0
for id in "${tasks[@]}";do wait "$id"||status=1;done
exit "$status"
