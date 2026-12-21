#!/usr/bin/env bash
set -euo pipefail
D=forks/fork_2/analysis/v88-plan
v=forks/fork_2/agent_v87.py
python3 -IB "$D/../v87-build/verify-Codex.py" --frozen
for k in words words-transfer words-reader words-reserve renewal checks;do
    python3 -IB "$D/$k-Codex.py" --archive
done
for k in equivalence transfer protected revision;do python3 -IB "$D/$k-Codex.py" "$D";done
python3 -IB "$D/veto-run-Codex.py" "$D" "$v" verify dialogue weaving fresh numbers interrupted
for group in envelope schedule trace;do python3 -IB "$D/veto-$group-Codex.py" "$D" "$v" verify;done
python3 -IB "$D/verify-Codex.py"
