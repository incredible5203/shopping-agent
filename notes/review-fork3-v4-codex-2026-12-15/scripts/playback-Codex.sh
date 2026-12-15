#!/bin/bash
# From private/oro pass the v3 checkout, v3 runs, v4 runs and an empty output directory.
set -eu
script=$(realpath "$(dirname "$0")/playback-Codex.py")
out=$(realpath "$4")
mkdir -p "$out"
for version in 3 4
do
    (
        echo "v$version hash seed 0"
        PYTHONHASHSEED=0 python3 -s -P -B "$script" "$1" "$2" "$3" "--v$version"
    ) > "$out/v$version.txt" &
    jobs[$version]=$!
done
wait "${jobs[3]}"
wait "${jobs[4]}"
cat "$out/v3.txt" "$out/v4.txt"
