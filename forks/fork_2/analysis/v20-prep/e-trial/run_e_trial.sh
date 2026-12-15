#!/bin/bash
# Run change E's pre-registered trial replays (README.md beside this file), one race after another.
# usage: run_e_trial.sh WORKROOT   (WORKROOT holds replayNN/ for races 49-53, outside the repository)
set -u
ROOT=/work/_tensor/oro/private/oro
W=$1
V17=$ROOT/forks/fork_2/analysis/v17-build
OUT=$ROOT/forks/fork_2/analysis/v20-prep/e-trial/out
ARMS="v19=$ROOT/forks/fork_2/agent_v19.py v19e=$ROOT/forks/fork_2/analysis/v20-prep/e-trial/v19e.py"
mkdir -p $OUT
for r in 49 50 51 52 53; do
  cd $W/replay$r
  for a in v19 v19e; do
    python3 -I -B $V17/finish_replay.py $r $a $ARMS > $OUT/finish_replay${r}_$a.out 2>&1; echo "exit $?" >> $OUT/finish_replay${r}_$a.out
    python3 -I -B $V17/finish_replay.py $r $a $ARMS --task-items > $OUT/finish_replay${r}_${a}_task.out 2>&1; echo "exit $?" >> $OUT/finish_replay${r}_${a}_task.out
    python3 -I -B $V17/decline_replay.py $r $a $ARMS > $OUT/decline_replay${r}_$a.out 2>&1; echo "exit $?" >> $OUT/decline_replay${r}_$a.out
  done
  echo "race $r done $(date -u +%H:%M)"
done
