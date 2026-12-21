#!/usr/bin/env bash
# Each harness has its own output area. Preserve the original expectations.
set -euo pipefail
D=forks/fork_2/analysis/v90-plan
w=$1
shift
for k in "$@"; do
    q=$w/focused/$k
    mkdir -p "$q/arms"
    cp "$w/arms/"{base89,slim,scope,stretch,wide,waiver,wait90,repeat90,paired,label}.py "$q/arms/"
    python3 -IB "$D/$k-Codex.py" "$q" > "$q/run.log" 2>&1 || { tail -12 "$q/run.log";exit 1; }
    for f in "$D/$k"-Codex.json*;do cmp "$q/${f##*/}" "$f";done
    echo "$k"
done
