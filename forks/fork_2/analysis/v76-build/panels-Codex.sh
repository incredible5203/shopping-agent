#!/usr/bin/env bash
# Independent invocations use distinct output paths. The combined experiment owns the interaction trace.
set -euo pipefail
A=forks/fork_2/analysis
I=$A/v76-plan
W=$1
ids=()
bash "$I/priced-Codex.sh" "$W" >"$W/k.log" 2>&1 & ids+=("$!")
bash "$I/adjacent-Codex.sh" "$W" >"$W/adjacent.log" 2>&1 & ids+=("$!")
bash "$I/panels-Codex.sh" "$W" >"$W/others.log" 2>&1 & ids+=("$!")
( python3 -IB "$I/boundaries-Codex.py" "$W" v75 n u b
  python3 -IB "$I/contact-Codex.py" "$W" v75 n u b ) >"$W/boundaries.log" 2>&1 & ids+=("$!")
( python3 -IB "$I/routes-Codex.py" "$W" v75 j
  python3 -IB "$I/transfer-Codex.py" "$W" v75 j k
  python3 -IB "$I/facts-Codex.py" "$W" v75 k ) >"$W/routes.log" 2>&1 & ids+=("$!")
for id in "${ids[@]}";do wait "$id";done
