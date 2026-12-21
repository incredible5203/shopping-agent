#!/usr/bin/env bash
set -euo pipefail
j=$(dirname "$0")
q=$1
shift
jobs=()
for k in stop more blind envelope prior wax;do
    python3 -IB "$j/replay-edits-Codex.py" "$q" "$k" "$@" > "$q/$k.log" 2>&1 & jobs+=("$!")
done
for id in "${jobs[@]}";do wait "$id";done
