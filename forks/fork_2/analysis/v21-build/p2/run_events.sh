#!/bin/bash
# v21's event cells (P1: v19 and v20; P2's own: v21), on the replica's checkout_events, approved by the user with P1
# and P2 and checked by the fork_3 session (c17a329f7). AE: the 30 one-item tasks, seed 0, limit $0.60; KE6: six-goal
# baskets, seeds 0-3, limit $0.30 a run. The key is read by the runner from KEY_FILE and never printed.
set -u
ROOT=/work/_tensor/oro/private/oro
cd $ROOT
export KEY_FILE=/home/anthony/.oro-openrouter-key
BUILD=$(git -c safe.directory=$PWD rev-parse HEAD)
OUT=/work/_tensor/oro/local-runs/anthony-2026-12-15/v21-events; mkdir -p $OUT
V19=v19:forks/fork_2/agent_v19.py:23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c
V20=v20:forks/fork_2/agent_v20.py:5bd97c54a80a862161c51296d7e0b44e52c813ed8b14dcf699e03772a1986b37
V21=v21:forks/fork_2/agent.py:68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08
for spec in $V19 $V20 $V21; do f=${spec#*:}; f=${f%%:*}; s=${spec##*:}; [ "$(sha256sum $f | cut -d' ' -f1)" = "$s" ] || { echo "$f is not $s"; exit 2; }; done
echo "BUILD $BUILD" > $OUT/times.txt; echo "events start $(date -u +%FT%TZ)" >> $OUT/times.txt
: > $OUT/jobs.txt
for arm in $V19 $V20 $V21; do
  echo "$OUT $BUILD $arm AE 0 0.60" >> $OUT/jobs.txt
  for s in 0 1 2 3; do echo "$OUT $BUILD $arm KE6 $s 0.30" >> $OUT/jobs.txt; done
done
xargs -P 4 -L 1 bash forks/fork_2/analysis/v21-build/p2/run_cell_v21.sh < $OUT/jobs.txt >> $OUT/times.txt 2>&1
echo "events end $(date -u +%FT%TZ)" >> $OUT/times.txt
