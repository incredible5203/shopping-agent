#!/usr/bin/env bash
# Verify committed evidence without any local session recordings.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v91-plan
python3 -IB "$A/v90-build/verify-Codex.py" --frozen
python3 -IB "$D/checks-Codex.py" --archive
for panel in studio scope field new;do python3 -IB "$D/dialogue-Codex.py" "$D" "$panel";done
for mode in cross coastal survival links mix types;do
    python3 -IB "$D/$mode-Codex.py" "$D"
done
python3 -IB "$D/decision-Codex.py"
