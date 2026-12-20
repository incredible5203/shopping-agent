#!/usr/bin/env bash
# The v76 plan panel runner calls its test slot k. Keep the two byte streams in separate roots.
set -euo pipefail
A=forks/fork_2/analysis
I=$A/v76-plan
B=$A/v76-build
W=$1
D=$W/direct
cp -a "$W/review" "$D/"
cp "$D/arms/directrule.py" "$D/arms/k.py"
cp "$W/arms/"{j,v75}.py "$D/arms/"
cmp "$W/arms/directrule.py" "$D/arms/k.py"
ids=()
bash "$I/priced-Codex.sh" "$D" >"$D/panels.log" 2>&1 & ids+=("$!")
( python3 -IB "$I/transfer-Codex.py" "$D" k
  python3 -IB "$I/facts-Codex.py" "$D" k ) >"$D/transfer.log" 2>&1 & ids+=("$!")
python3 -IB "$B/optics-Codex.py" "$W" directrule >"$D/optics.log" 2>&1 & ids+=("$!")
for id in "${ids[@]}";do wait "$id";done
