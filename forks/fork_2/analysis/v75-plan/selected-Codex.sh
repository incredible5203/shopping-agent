#!/usr/bin/env bash
set -euo pipefail
M=forks/fork_2/analysis/v75-plan
root=$1
arm=$2
bash "$M/panel-Codex.sh" "$root" "$arm" stress pack baskets expiry permission new duties fresh conflict
for test in limits meaning;do
   python3 -IB "$M/$test-Codex.py" "$root/arms/$arm.py" > "$root/$test-$arm.json"
   echo "$test $arm"
done
