#!/usr/bin/env bash
# Read-only validation of the archived evidence. Run at private/oro.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v94-dependencies
if test "${1:-}" = --history;then
    shift
    bash "$A/v94-plan/verify-Codex.sh" "$@"
fi
for k in graph flow inventory;do python3 -IB "$D/$k-Codex.py" --check;done
python3 -IB "$D/checks-Codex.py" --archive
for k in compare-orders between read conditions shift mix components locals trace timing cross survival coastal;do
    python3 -IB "$D/$k-Codex.py" "$D"
done
python3 -IB "$D/decision-Codex.py" "$@"
