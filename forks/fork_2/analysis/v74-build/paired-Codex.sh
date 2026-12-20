#!/usr/bin/env bash
# From private/oro with a freshly verified handoff in work/review.
set -euo pipefail
D=forks/fork_2/analysis/v74-plan
work=$1
arm=$2
case "$arm" in
    k|v73|fixed) ;;
    *) exit 2 ;;
esac
for name in pack permission new duties fresh conflict; do
    study=$name
    flags=()
    if [ "$name" = new ];then study=permission; flags=(--holdout);fi
    python3 -IB "$D/$study-Codex.py" "$work/review" "$arm" "${flags[@]}" > "$work/$name-$arm.json"
    echo "$name $arm"
done
