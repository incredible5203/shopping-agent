#!/usr/bin/env bash
# Rescore the archived comparisons. Pass --installed until v93 is replaced.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v94-plan
python3 -IB "$A/v93-build/verify-Codex.py" --frozen
python3 -IB "$D/checks-Codex.py" --archive
python3 -IB "$D/matrix-Codex.py" "$D" check
for study in coastal cross survival mix revision paths shift timing latency holdout continuity; do
    python3 -IB "$D/$study-Codex.py" "$D"
done
python3 -IB "$D/decision-Codex.py" "$@"
