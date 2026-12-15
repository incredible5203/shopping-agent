#!/bin/bash
# The v21 event cells on six-goal baskets, again, on stage G's bytes (the repair of bar B2's stop, approved by the user:
# "I approve the repair in v21. Go ahead"). KE6, seeds 0-3, limit $0.30 a run. The first event runs stay in v21-events.
set -u
ROOT=/work/_tensor/oro/private/oro
cd $ROOT
export KEY_FILE=/home/anthony/.oro-openrouter-key
BUILD=$(git -c safe.directory=$PWD rev-parse HEAD)
SHA=68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08
[ "$(sha256sum forks/fork_2/agent.py | cut -d' ' -f1)" = "$SHA" ] || { echo "agent.py is not stage G"; exit 2; }
OUT=/work/_tensor/oro/local-runs/anthony-2026-12-15/v21-events-g; mkdir -p $OUT
echo "BUILD $BUILD" > $OUT/times.txt; echo "start $(date -u +%FT%TZ)" >> $OUT/times.txt
: > $OUT/jobs.txt
for s in 0 1 2 3; do echo "$OUT $BUILD v21:forks/fork_2/agent.py:$SHA KE6 $s 0.30" >> $OUT/jobs.txt; done
xargs -P 4 -L 1 bash forks/fork_2/analysis/v21-build/p2/run_cell_v21.sh < $OUT/jobs.txt >> $OUT/times.txt 2>&1
echo "end $(date -u +%FT%TZ)" >> $OUT/times.txt
