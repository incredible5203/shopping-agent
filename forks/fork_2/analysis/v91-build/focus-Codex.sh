#!/usr/bin/env bash
# Keep each original comparison in a dedicated directory.
set -euo pipefail
D=forks/fork_2/analysis/v91-plan
w=$1
shift
for n in "$@";do
    q=$w/focused/$n
    mkdir -p "$q/arms"
    cp "$w/arms/"{sender91,base90}.py "$q/arms/"
    python3 -IB "$D/$n-Codex.py" "$q" > "$q/run.log" 2>&1 || { tail -14 "$q/run.log";exit 1; }
    for f in "$D/$n"-Codex.json*;do cmp "$q/${f##*/}" "$f";done
    echo "$n"
done
