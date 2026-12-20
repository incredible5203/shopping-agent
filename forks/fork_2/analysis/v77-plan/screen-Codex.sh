#!/usr/bin/env bash
# From private/oro, on the pinned freeze.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v77-plan
q=$1
ids=()
for arms in 'v76 layout' 'spaces shared' 'both cached' 'bounded' 'flag' 'answered';do
  (
    for arm in $arms;do
        python3 -IB "$P/compare-Codex.py" "$q" "$arm" routes conversations optics
    done
  ) >"$q/check-${arms%% *}.log" 2>&1 & ids+=("$!")
done
(
  for arm in v76 property fact bounded answered;do python3 -IB "$P/compare-Codex.py" "$q" "$arm" facts;done
) > "$q/check-facts.log" 2>&1 & ids+=("$!")
for id in "${ids[@]}";do wait "$id";done
