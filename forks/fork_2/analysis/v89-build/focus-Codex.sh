#!/usr/bin/env bash
# Keep each family in its own scratch space, away from historical reports.
set -euo pipefail
D=forks/fork_2/analysis/v89-plan
w=$1
shift
one(){
    local k=$1 q=$w/focused/$1
    mkdir -p "$q/arms"
    cp "$w/arms/"{joint89,amount,factual}.py "$q/arms/"
    python3 -IB "$D/$k-Codex.py" "$q" > "$q/run.log" 2>&1 || { tail -12 "$q/run.log";return 1; }
    for f in "$D/$k"-Codex.json*;do cmp "$q/${f##*/}" "$f";done
    if test "$k" = boundaries;then for f in "$D"/*-joint-Codex.json.xz;do cmp "$q/${f##*/}" "$f";done;fi
    echo "$k"
}
for k in "$@";do one "$k";done
