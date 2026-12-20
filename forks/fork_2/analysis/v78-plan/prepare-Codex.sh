#!/usr/bin/env bash
# From private/oro at the frozen v77 revision.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v78-plan
q=$1
mkdir -p "$q"
python3 -IB "$A/v77-build/verify-Codex.py" --frozen
python3 -IB "$J/trials-Codex.py" "$q" v73 v77 layout reuse stop hold pair words union broad weak blanket chain last signal final
python3 -IB "$A/v74-plan/prepare-Codex.py" "$q"
cp "$A/../agent_v76.py" "$q/arms/v76.py"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$q/review"
