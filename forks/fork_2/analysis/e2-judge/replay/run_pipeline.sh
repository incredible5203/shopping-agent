#!/bin/bash
# Rebuild the E2 replay's inputs for one race from its public harvest, then replay a version.
# Usage: run_pipeline.sh RACE RAW_DIR WORK_DIR [VERSION ...]   (WORK_DIR outside the repository; VERSION as in engine51.PATHS)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
RACE=$1; RAW=$2; WORK=$3; shift 3
mkdir -p "$WORK"; cd "$WORK"
python3 -B "$HERE/load.py" "$RACE" "$RAW"
python3 -B "$HERE/replies.py" "$RACE"
python3 -B "$HERE/vocab.py" "$RACE"
python3 -B "$HERE/reveals_run2.py" "$RACE"
python3 -B "$HERE/searches.py" "$RACE"
python3 -B "$HERE/needs.py" "$RACE"
for V in "$@"; do python3 -B "$HERE/field_own.py" "$RACE" "$V" > "field_own${RACE}_${V}.out"; done
