#!/usr/bin/env bash
# Rescore the committed observations. Pass --installed while v91 is still installed.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v92-plan
python3 -IB "$A/v90-build/verify-Codex.py" --frozen
python3 -IB "$A/v91-build/implement-Codex.py"
python3 -IB "$D/checks-Codex.py" --archive
for n in wording currency new scope studio field paper;do
    python3 -IB "$D/dialogue-Codex.py" "$D" "$n"
    python3 -IB "$D/paths-Codex.py" "$D" "$n"
done
for mode in cross coastal survival mix types;do python3 -IB "$D/$mode-Codex.py" "$D";done
for study in basket revision;do python3 -IB "$D/side-effects-Codex.py" "$D" "$study";done
python3 -IB "$D/decision-Codex.py" "$@"
