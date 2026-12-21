#!/usr/bin/env bash
# Verify source identity and re-score the local archives from private/oro.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v90-plan
v=forks/fork_2/agent_v89.py
python3 -IB "$A/v89-build/verify-Codex.py" --frozen
python3 -IB "$D/checks-Codex.py" --archive
for k in ceiling-check ceiling-trace ceiling-repeat denial;do
    python3 -IB "$D/$k-Codex.py" "$D" "$v" verify
done
for k in change change-alias caption caption-stress change-wait current-only;do
    python3 -IB "$D/$k-Codex.py" --archive
done
for k in field scope-check cross coastal other cart-cross;do
    python3 -IB "$D/$k-Codex.py" "$D"
done
python3 -IB "$D/decision-Codex.py"
echo 'Verified the v90 decision against frozen v89.'
