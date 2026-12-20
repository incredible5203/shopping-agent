#!/usr/bin/env bash
# Keep all generated sources outside the repository.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v79-plan
q=$1
mkdir -p "$q"
python3 -IB "$A/v78-build/verify-Codex.py" --frozen
python3 -IB "$J/trials-Codex.py" "$q"
python3 -IB "$A/v74-plan/prepare-Codex.py" "$q"
for version in v76 v77;do cp "$A/../agent_$version.py" "$q/arms/$version.py";done
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$q/review"
