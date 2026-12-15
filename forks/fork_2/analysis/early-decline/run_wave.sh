#!/bin/bash
# The early-decline paid test (section 9 of early-decline-root-cause-2026-12-15.md; approved by the user): v18, v21 and
# the source on replica baskets with race-sized observations (run_cell_ed.sh). KW6 seeds 0-3, KW4 seeds 0-1.
# Run limits: the fork's arms $0.28 (KW6) and $0.30 (KW4), the source $0.36; the sum of all limits is $5.60, inside the
# $5.64 left in ledger D-F2-1. The key is read by the runner from KEY_FILE and never printed.
set -u
ROOT=/work/_tensor/oro/private/oro
HERE=$ROOT/forks/fork_2/analysis/early-decline
cd $ROOT
export KEY_FILE=/home/anthony/.oro-openrouter-key
BUILD=$(git -c safe.directory=$PWD rev-parse HEAD)
OUT=/work/_tensor/oro/local-runs/anthony-2026-12-15/early-decline-kw; mkdir -p $OUT
V18=v18:forks/fork_2/agent_v18.py:9ea1bde8769a937686a5c316140eea3629138006986c6cf15c098f341716b8d7
V21=v21:forks/fork_2/agent_v21.py:68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08
SRC=src:forks/fork_2/control/agent_v8.py:5f958d105e4e7575f9f1999c8ac78c734289b2d4b9fe90507b2cebf173f85a07
echo "BUILD $BUILD" > $OUT/times.txt; echo "wave start $(date -u +%FT%TZ)" >> $OUT/times.txt
: > $OUT/jobs.txt
for s in 0 1 2 3; do
  echo "$OUT $BUILD $V18 KW6 $s 0.28" >> $OUT/jobs.txt
  echo "$OUT $BUILD $V21 KW6 $s 0.28" >> $OUT/jobs.txt
  echo "$OUT $BUILD $SRC KW6 $s 0.36" >> $OUT/jobs.txt
done
for s in 0 1; do
  echo "$OUT $BUILD $V18 KW4 $s 0.30" >> $OUT/jobs.txt
  echo "$OUT $BUILD $V21 KW4 $s 0.30" >> $OUT/jobs.txt
  echo "$OUT $BUILD $SRC KW4 $s 0.36" >> $OUT/jobs.txt
done
awk '{s += $6} END {printf "sum of run limits $%.2f\n", s}' $OUT/jobs.txt >> $OUT/times.txt
xargs -P 4 -L 1 bash $HERE/run_cell_ed.sh < $OUT/jobs.txt >> $OUT/times.txt 2>&1
echo "wave end $(date -u +%FT%TZ)" >> $OUT/times.txt
