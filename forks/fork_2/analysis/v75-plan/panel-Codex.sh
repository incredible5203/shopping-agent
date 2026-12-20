#!/usr/bin/env bash
# Separate the simulated episodes from the independent store and reply controls.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v74-plan
T=$A/v74-build
work=$1
arm=$2
shift 2
for name in "$@";do
    program=$D/$name-Codex.py
    args=("$work/review" "$arm")
    case $name in
        new) program=$D/permission-Codex.py;args+=(--holdout);;
        baskets|expiry) program=$T/$name-Codex.py;args=("$work/arms/$arm.py");;
        stress) program=$T/stress-Codex.py;;
    esac
    python3 -IB "$program" "${args[@]}" > "$work/out-$name-$arm.json"
    mv "$work/out-$name-$arm.json" "$work/$name-$arm.json"
    echo "$name $arm"
done
