#!/usr/bin/env bash
set -euo pipefail
A=forks/fork_2/analysis
M=$A/v83-plan
Q=$A/v82-plan
q=$1
tasks=()
for n in workshop contacts aliases budget promises phrasing boundary;do
    python3 -IB "$Q/$n-Codex.py" "$q" mqw mqwax >"$q/$n.log" 2>&1 & tasks+=("$!")
done
python3 -IB "$A/v82-build/aquatics-Codex.py" "$q" mqw local mqwax >"$q/aquatics.log" 2>&1 & tasks+=("$!")
python3 -IB "$M/contrast-Codex.py" "$q" v82 mqw local prefix drop lock >"$q/garden.log" 2>&1 & tasks+=("$!")
python3 -IB "$M/contrast-Codex.py" "$q" mqwax mqwa mqwx a x >"$q/alternative.log" 2>&1 & tasks+=("$!")
for i in "${tasks[@]}";do wait "$i";done
