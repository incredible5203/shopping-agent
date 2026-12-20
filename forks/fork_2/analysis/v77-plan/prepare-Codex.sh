#!/usr/bin/env bash
# Use the actual immutable v76 file and unmodified linked harnesses.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v77-plan
q=$1
mkdir -p "$q"
python3 -IB "$A/v76-build/verify-Codex.py" --frozen
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$q/review"
python3 -IB "$P/trials-Codex.py" "$q" v73 v76 layout spaces shared both cached bounded flag answered property fact
python3 -IB "$A/v74-plan/prepare-Codex.py" "$q"
