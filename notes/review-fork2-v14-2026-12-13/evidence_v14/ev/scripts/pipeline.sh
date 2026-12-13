#!/bin/bash
# Rebuild E2 replay inputs for one race (as run_pipeline.sh, but with python3 -I), into WORK/race$RACE.
set -e
REPO=/work/_tensor/oro/private/oro
HERE=$REPO/forks/fork_2/analysis/e2-judge/replay
RACE=$1; RAW=$2; WORK=/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/work/race$RACE
mkdir -p "$WORK"; cd "$WORK"
python3 -I "$HERE/load.py" "$RACE" "$RAW"
python3 -I "$HERE/replies.py" "$RACE"
python3 -I "$HERE/vocab.py" "$RACE"
python3 -I "$HERE/reveals_run2.py" "$RACE" > reveals_run2.out
python3 -I "$HERE/searches.py" "$RACE"
python3 -I "$HERE/needs.py" "$RACE" > needs.out
echo done $RACE
