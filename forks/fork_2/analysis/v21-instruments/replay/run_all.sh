#!/bin/bash
# v21 phase I: rebuild the replay inputs of races 49-54 on the repaired instrument (pipeline_v21.py), then replay the
# v19 and v20 arms on them (replay_v21.py: end path in both modes, decline path), and judge (judge_v21.py,
# instrument_check.py). Work folders: WORKROOT/v21-replay<RACE> (eps<RACE>.pkl linked from the v20 build's folders).
# usage: run_all.sh WORKROOT [RACE ...]   (default 49-54)   Logs and judge outputs go to ./out/.
set -u
ROOT=/work/_tensor/oro/private/oro
HERE=$(cd "$(dirname "$0")" && pwd)
W=$1; shift
RACES=${*:-49 50 51 52 53 54}
OUT=$HERE/out/replays
mkdir -p $OUT
ARMS="v19=$ROOT/forks/fork_2/agent_v19.py v20=$ROOT/forks/fork_2/agent_v20.py"
for r in $RACES; do
  cd $W/v21-replay$r
  if [ ! -f needs$r.pkl ] || [ ! -f coverage$r.json ]; then
    python3 -I -B $HERE/pipeline_v21.py $ROOT $r . > $OUT/pipeline$r.out 2>&1; echo "exit $?" >> $OUT/pipeline$r.out
  fi
  for arm in v19 v20; do
    python3 -I -B $HERE/replay_v21.py $ROOT $r finish $arm $ARMS > $OUT/finish_replay${r}_$arm.out 2>&1; echo "exit $?" >> $OUT/finish_replay${r}_$arm.out
    python3 -I -B $HERE/replay_v21.py $ROOT $r finish $arm $ARMS --task-items > $OUT/finish_replay${r}_${arm}_task.out 2>&1; echo "exit $?" >> $OUT/finish_replay${r}_${arm}_task.out
    python3 -I -B $HERE/replay_v21.py $ROOT $r decline $arm $ARMS > $OUT/decline_replay${r}_$arm.out 2>&1; echo "exit $?" >> $OUT/decline_replay${r}_$arm.out
  done
  echo "race $r done $(date -u +%H:%M)"
done
cd $HERE
python3 -I -B instrument_check.py $W $RACES > out/instrument_check.out 2>&1; echo "instrument_check exit $?"
python3 -I -B judge_v21.py v19 v20 $W $RACES > out/judge_v19_v20.out 2>&1; echo "judge exit $?"
