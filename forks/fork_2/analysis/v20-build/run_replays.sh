#!/bin/bash
# v20 judge (plan section 3, offline items 5 and 6): the end-path replay in both modes and the decline-path replay of
# the v20 arm on races 49-53. v19's side is the e-trial's v19 arm (same inputs, same scripts, outputs in
# ../v20-prep/e-trial/out/ and pickles in the work directories), which these scripts reproduce exactly.
# usage: run_replays.sh WORKROOT V20_PATH
set -u
ROOT=/work/_tensor/oro/private/oro
W=$1; V20=$(realpath "$2")
V17=$ROOT/forks/fork_2/analysis/v17-build
OUT=$ROOT/forks/fork_2/analysis/v20-build/out/replays
mkdir -p $OUT
for r in 49 50 51 52 53; do
  cd $W/replay$r
  ARMS="v19=$ROOT/forks/fork_2/agent_v19.py v20=$V20"
  python3 -I -B $V17/finish_replay.py $r v20 $ARMS > $OUT/finish_replay${r}_v20.out 2>&1; echo "exit $?" >> $OUT/finish_replay${r}_v20.out
  python3 -I -B $V17/finish_replay.py $r v20 $ARMS --task-items > $OUT/finish_replay${r}_v20_task.out 2>&1; echo "exit $?" >> $OUT/finish_replay${r}_v20_task.out
  python3 -I -B $V17/decline_replay.py $r v20 $ARMS > $OUT/decline_replay${r}_v20.out 2>&1; echo "exit $?" >> $OUT/decline_replay${r}_v20.out
  echo "race $r done $(date -u +%H:%M)"
done
