#!/bin/bash
# The v21 judge, plan section 4 item 6: the v21 arm replayed on the repaired race replay (races 49-54), then the bars
# against v20 and v19 (whose arms phase I replayed on the same inputs). Not for A-C (I7).
set -u
ROOT=/work/_tensor/oro/private/oro
R=$ROOT/forks/fork_2/analysis/v21-instruments/replay
OUT=$ROOT/forks/fork_2/analysis/v21-build/out/replays
W=/work/_tensor/oro/local-runs/anthony-2026-12-15
V21=$W/v21-stages/agent_v21_f.py
mkdir -p $OUT
for r in 49 50 51 52 53 54; do
  cd $W/v21-replay$r
  python3 -I -B $R/replay_v21.py $ROOT $r finish v21 v21=$V21 > $OUT/finish_replay${r}_v21.out 2>&1; echo "exit $?" >> $OUT/finish_replay${r}_v21.out
  python3 -I -B $R/replay_v21.py $ROOT $r finish v21 v21=$V21 --task-items > $OUT/finish_replay${r}_v21_task.out 2>&1; echo "exit $?" >> $OUT/finish_replay${r}_v21_task.out
  python3 -I -B $R/replay_v21.py $ROOT $r decline v21 v21=$V21 > $OUT/decline_replay${r}_v21.out 2>&1; echo "exit $?" >> $OUT/decline_replay${r}_v21.out
  echo "race $r done $(date -u +%H:%M)"
done
cd $R
python3 -I -B judge_v21.py v20 v21 $W 49 50 51 52 53 54 > $OUT/../judge_v20_v21.out 2>&1; echo "judge v20 v21 exit $?"
python3 -I -B judge_v21.py v19 v21 $W 49 50 51 52 53 54 > $OUT/../judge_v19_v21.out 2>&1; echo "judge v19 v21 exit $?"
