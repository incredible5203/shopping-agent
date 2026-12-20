#!/usr/bin/env bash
set -euo pipefail
A=forks/fork_2/analysis
E=$A/v75-build
M=$A/v75-plan
I=$A/v76-plan
H=$1
ids=()
bash "$M/panel-Codex.sh" "$H" k stress pack baskets expiry >"$H/price-order.log" 2>&1 & ids+=("$!")
bash "$M/panel-Codex.sh" "$H" k permission new duties fresh conflict >"$H/price-approval.log" 2>&1 & ids+=("$!")
( for name in limits meaning;do python3 -IB "$M/$name-Codex.py" "$H/arms/k.py" > "$H/$name-k.json";done
  python3 -IB "$M/late-Codex.py" "$H" k > "$H/late-k.log"
  python3 -IB "$E/events-Codex.py" "$H/arms/k.py" > "$H/events-k.json"
  python3 -IB "$M/branch-Codex.py" "$H" v75 k > "$H/branch-k.json" ) & ids+=("$!")
( python3 -IB "$E/scope-Codex.py" "$H" k
  python3 -IB "$I/boundaries-Codex.py" "$H" k
  python3 -IB "$I/contact-Codex.py" "$H" k
  python3 -IB "$I/routes-Codex.py" "$H" k ) & ids+=("$!")
python3 -IB "$I/joint-Codex.py" "$H" & ids+=("$!")
python3 -IB "$I/interaction-Codex.py" "$H/review" >"$H/combined.json" & ids+=("$!")
for id in "${ids[@]}";do wait "$id";done
