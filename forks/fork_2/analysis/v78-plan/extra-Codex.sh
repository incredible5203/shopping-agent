#!/usr/bin/env bash
# Regenerate the payment and reply controls in their own directory.
set -euo pipefail
A=forks/fork_2/analysis
H=$A/v77-build
q=$1
arm=$2
dest=$q/extra
mkdir -p "$dest/arms"
cp "$q/arms/"{v76,v77}.py "$q/arms/$arm.py" "$dest/arms/"
python3 -IB "$H/confirm-Codex.py" "$dest" "$arm" &
task=$!
python3 -IB "$H/textiles-Codex.py" "$dest" v77 "$arm"
python3 -IB "$H/press-Codex.py" "$dest" v76 v77 "$arm"
wait "$task"
