#!/usr/bin/env bash
# Use a separate root per historical comparison.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v77-build
q=$1
arm=$2
dest=$q/retained-$arm
mkdir -p "$dest/arms"
cp "$q/sources.json" "$dest/"
cp "$q/arms/"{v73,u72,u58,base,c}.py "$q/arms/$arm.py" "$dest/arms/"
bash "$P/regress-Codex.sh" "$dest" "$arm" > "$q/$arm-retained.log" 2>&1 || { tail -16 "$q/$arm-retained.log";exit 1; }
tail -16 "$q/$arm-retained.log"
