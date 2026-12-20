#!/usr/bin/env bash
set -euo pipefail
A=forks/fork_2/analysis
M=$A/v75-plan
I=$A/v76-plan
E=$A/v75-build
P=$A/v77-plan
q=$1
arm=$2
ids=()
bash "$M/panel-Codex.sh" "$q" "$arm" stress pack baskets expiry >"$q/order-$arm.log" 2>&1 & ids+=("$!")
bash "$M/panel-Codex.sh" "$q" "$arm" permission new duties fresh conflict >"$q/approval-$arm.log" 2>&1 & ids+=("$!")
(
 for test in limits meaning;do python3 -IB "$M/$test-Codex.py" "$q/arms/$arm.py" > "$q/$test-$arm.json";done
 python3 -IB "$M/late-Codex.py" "$q" "$arm" > "$q/late-$arm.log"
 python3 -IB "$E/events-Codex.py" "$q/arms/$arm.py" > "$q/events-$arm.json"
 python3 -IB "$M/branch-Codex.py" "$q" v76 "$arm" > "$q/branch-$arm.json"
) & ids+=("$!")
(
 python3 -IB "$E/scope-Codex.py" "$q" "$arm"
 for test in boundaries contact transfer;do python3 -IB "$I/$test-Codex.py" "$q" "$arm";done
) & ids+=("$!")
python3 -IB "$P/interaction-Codex.py" "$q/review" "$arm" > "$q/combined-$arm.json" & ids+=("$!")
for id in "${ids[@]}";do wait "$id";done
