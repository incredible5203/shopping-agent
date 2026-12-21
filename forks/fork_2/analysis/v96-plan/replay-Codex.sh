#!/usr/bin/env bash
# Run from private/oro with isolated Python 3.12. Full replay writes local evidence and scratch programs.
set -euo pipefail
j=forks/fork_2/analysis/v96-plan
if test "${1:-}" = --check;then
    python3 -IB "$j/verify-Codex.py"
    exit
fi
q=$(mktemp -d)
echo "Local replay in $q"
python3 -IB "$j/profile-Codex.py"
python3 -IB "$j/index-Codex.py"
for t in trials study revised;do python3 -IB "$j/$t-Codex.py" "$q";done
python3 -IB "$j/checks-Codex.py" "$q" --focus
python3 -IB "$j/checks-Codex.py" "$q"
for t in extension boundary limits full trace-terms scope decision guards mixed overlap;do
    python3 -IB "$j/$t-Codex.py" "$q"
done
python3 -IB "$j/verify-Codex.py"
