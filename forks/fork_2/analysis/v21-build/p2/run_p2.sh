#!/bin/bash
# v21 P2, the part without checkout events (plan section 4; the user: "I approve the P1 and P2 paid runs"):
# the smoke (the 30 replica tasks; the four-goal baskets) and K6, KL6, KP6 x seeds 0-3, on v21's bytes as committed
# in the build commit. Limits as v20's P2 (about 2.6 times its cost). The key is read by the runners from KEY_FILE and
# never printed. The event cells (P1 and P2's own) wait for the fork_3 session's check of checkout_events.
set -u
ROOT=/work/_tensor/oro/private/oro
cd $ROOT
export KEY_FILE=/home/anthony/.oro-openrouter-key
BUILD=$(git -c safe.directory=$PWD rev-parse 8fbdef1ef)
SHA=a69689fddf4eb8a1a321c28375a2eae487652ef78dffded5bd8de5d5bb305b5b
[ "$(sha256sum forks/fork_2/agent.py | cut -d' ' -f1)" = "$SHA" ] || { echo "agent.py is not v21's bytes"; exit 2; }
OUT=/work/_tensor/oro/local-runs/anthony-2026-12-15/v21-p2; mkdir -p $OUT
echo "BUILD $BUILD" > $OUT/times.txt; echo "p2 start $(date -u +%FT%TZ)" >> $OUT/times.txt
( python3 -I -B forks/fork_2/replica_eval.py --out forks/fork_2/eval/run84-f2v21-subject-replica --slots X0 --build "$BUILD" --path X0=forks/fork_2/agent.py --artifact X0=$SHA --key-file "$KEY_FILE" --limit-usd 0.60 --workers 1 --per-episode-calls 120 --store-variants subject_shopper > $OUT/run84.log 2>&1; echo "run84 exit $?" >> $OUT/times.txt ) &
( python3 -I -B forks/fork_1/fork_eval.py --out forks/fork_2/eval/run85-f2v21-basket4-subject --slots X0 --build "$BUILD" --path X0=forks/fork_2/agent.py --artifact X0=$SHA --key-file "$KEY_FILE" --limit-usd 0.22 --workers 1 --per-episode-calls 120 --replica-basket 4 --replica-variants subject_shopper > $OUT/run85.log 2>&1; echo "run85 exit $?" >> $OUT/times.txt ) &
: > $OUT/jobs.txt
for cell in K6 KL6 KP6; do for s in 0 1 2 3; do echo "$OUT $BUILD v21:forks/fork_2/agent.py:$SHA $cell $s 0.30" >> $OUT/jobs.txt; done; done
xargs -P 4 -L 1 bash forks/fork_2/analysis/v20-prep/run_cell_v20.sh < $OUT/jobs.txt >> $OUT/times.txt 2>&1
wait
echo "p2 end $(date -u +%FT%TZ)" >> $OUT/times.txt
