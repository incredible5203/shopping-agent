#!/usr/bin/env bash
# From private/oro, with a freshly prepared v77 trial directory.
set -euo pipefail
P=forks/fork_2/analysis/v77-plan
q=$1
ids=()
bash "$P/screen-Codex.sh" "$q" & ids+=("$!")
for spec in 'edits v76 bounded answered' 'revisions v76 fact property bounded answered' 'lifecycle v76 answered' 'cache v76 bounded answered' 'refresh v76 bounded spaces answered';do
    read -ra job <<< "$spec"
    python3 -IB "$P/${job[0]}-Codex.py" "$q" "${job[@]:1}" >"$q/${job[0]}.log" 2>&1 & ids+=("$!")
done
(
 for arm in answered bounded;do
   bash "$P/selected-Codex.sh" "$q" "$arm" >"$q/$arm-selected.log" 2>&1
 done
) & ids+=("$!")
for id in "${ids[@]}";do wait "$id";done
python3 -IB "$P/verify-Codex.py" "$q" --panels > "$q/audit.json"
cmp "$P/outcomes-Codex.json.xz" "$q/outcomes-Codex.json.xz"
