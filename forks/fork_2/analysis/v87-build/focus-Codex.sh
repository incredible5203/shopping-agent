#!/usr/bin/env bash
# Start with the generated programs in the arms directory and a fresh output directory.
set -euo pipefail
q=$1
E=forks/fork_2/analysis/v87-plan
bash "$E/run-edits-Codex.sh" "$q" current slim pay confirmed verified
python3 -IB "$E/fresh-edit-Codex.py" "$q" current slim pay confirmed verified > "$q/fans.log"
python3 -IB "$E/recheck-edits-Codex.py" "$q" current slim pay confirmed verified
python3 -IB "$E/interruption-Codex.py" "$q" > "$q/interrupt.log"
python3 -IB "$E/revised-Codex.py" "$q" > "$q/revised.log"
python3 -IB "$E/revised-stores-Codex.py" "$q" > "$q/stores.log"
for k in interruption revised-payment revised-stores;do
    cmp "$E/$k-Codex.json" "$q/$k-Codex.json"
    cmp "$E/$k-Codex.json.xz" "$q/$k-Codex.json.xz"
done
echo 'Focused decisions reproduced.'
