#!/usr/bin/env bash
# Verify recorded data against the immutable source from private/oro.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v89-plan
v=forks/fork_2/agent_v88.py
python3 -IB "$A/v88-build/verify-Codex.py" --frozen
python3 -IB "$D/checks-Codex.py" --archive
for k in amount-check amount-waiver amount-trace authority-probe;do
    python3 -IB "$D/$k-Codex.py" "$D" "$v" verify
done
for k in revision revision-adjacent record-list locks;do
    python3 -IB "$D/$k-Codex.py" --archive
done
for k in pairs field closure cross boundaries overlap;do
    python3 -IB "$D/$k-Codex.py" "$D"
done
python3 -IB "$D/decision-Codex.py"
echo 'Verified the v89 decision against frozen v88.'
