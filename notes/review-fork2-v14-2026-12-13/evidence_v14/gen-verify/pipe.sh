#!/bin/bash
# Independent rebuild of replay inputs (python3 -I, -B), one race per call.
set -e
HERE=/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay
RACE=$1; RAW=$2; WORK=$3
mkdir -p "$WORK"; cd "$WORK"
export PYTHONDONTWRITEBYTECODE=1
python3 -I -B "$HERE/load.py" "$RACE" "$RAW"
python3 -I -B "$HERE/replies.py" "$RACE"
python3 -I -B "$HERE/vocab.py" "$RACE"
python3 -I -B "$HERE/reveals_run2.py" "$RACE"
python3 -I -B "$HERE/searches.py" "$RACE"
python3 -I -B "$HERE/needs.py" "$RACE"
