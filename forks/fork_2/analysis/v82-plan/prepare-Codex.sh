#!/usr/bin/env bash
set -euo pipefail
A=forks/fork_2/analysis
q=$1
python3 -IB "$A/v81-build/verify-Codex.py" --frozen
python3 -IB "$A/v82-plan/trials-Codex.py" "$q"
python3 -IB "$A/v74-plan/prepare-Codex.py" "$q"
for version in v76 v77;do cp "$A/../agent_$version.py" "$q/arms/$version.py";done
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$q/review"
