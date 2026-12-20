#!/usr/bin/env bash
# Pin the v75 panel names and run each proposed program against the same controlled tasks.
set -euo pipefail
A=forks/fork_2/analysis
E=$A/v75-build
M=$A/v75-plan
root=$1
ids=()
bash "$M/selected-Codex.sh" "$root" n > "$root/n.log" 2>&1 & ids+=("$!")
( python3 -IB "$E/scope-Codex.py" "$root" n b u layout g
  python3 -IB "$M/late-Codex.py" "$root" n nf
  python3 -IB "$E/events-Codex.py" "$root/arms/n.py" > "$root/events-n.json" ) >"$root/scope.log" 2>&1 & ids+=("$!")
( for name in n b u g nf;do python3 -IB "$M/limits-Codex.py" "$root/arms/$name.py" > "$root/limits-alt-$name.json";echo "$name";done
  python3 -IB "$M/branch-Codex.py" "$root" v75 n > "$root/branch.json"
  python3 -IB "$E/scope-Codex.py" "$root" nf ) > "$root/limits.log" 2>&1 & ids+=("$!")
( for name in f nf;do bash "$M/panel-Codex.sh" "$root" "$name" pack stress;done ) > "$root/budget.log" 2>&1 & ids+=("$!")
for id in "${ids[@]}";do wait "$id";done
