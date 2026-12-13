#!/bin/bash
# Independent rerun of the E2 replay pipeline + field_silent for v13 and v14, using python3 -I -B.
R=/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay
FS=/work/_tensor/oro/private/oro/forks/fork_2/analysis/v14-candidates/field_silent.py
V14=/work/_tensor/oro/private/oro/forks/fork_2/agent.py
RACE=$1; RAW=/work/_tensor/oro/harvest/race$1-$2/raw
W=/tmp/claude-1001/s/316611170844/scratchpad/v14wf/root-verify/replay/r$RACE
mkdir -p $W; cd $W
for s in load replies vocab reveals_run2 searches needs; do
  if [ $s = load ]; then python3 -I -B $R/$s.py $RACE $RAW; else python3 -I -B $R/$s.py $RACE; fi
done > pipeline.log 2>&1
python3 -I -B $FS $RACE v13 > fs_v13.out 2>&1
python3 -I -B $FS $RACE v14 v14=$V14 > fs_v14.out 2>&1
echo done $RACE
