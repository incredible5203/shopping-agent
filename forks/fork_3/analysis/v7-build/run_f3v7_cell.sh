#!/bin/bash
# One paid run of the fork_3 v7 candidate (forks/fork_3/agent.py at its build commit, before freezing) or of frozen v6
# (agent_v6.py, the baseline arm of KL and CE0) on one cell with one shopper seed (build-log-agent-v7.md).
# v6's runner with the file, commit and hashes read from analysis/v7-build/candidate.env (written at the build commit).
# Cells: J5's A-D and K2-K5; CE1's KE2 and KE3 (K2 and K3 tasks with checkout_events); KL's KL2 and KL3 (K2 and K3 tasks
# with several_lines and unit_counts); CE0 (the 30 one-item tasks with checkout_events). The key file is passed by path
# and never printed.
# usage: run_f3v7_cell.sh OUT_ROOT CELL SEED LIMIT_USD ARM ["TASK TASK ..."]     ARM: f3v7 | f3v6
set -u
ROOT=/work/_tensor/oro/private/oro
source $ROOT/forks/fork_3/analysis/v7-build/candidate.env
OUT_ROOT=$1; CELL=$2; SEED=$3; LIMIT=$4; NAME=$5
TASKS=${6:-}
case "$NAME" in
  f3v7) P=forks/fork_3/agent.py; SHA=$V7_SHA ;;
  f3v6) P=forks/fork_3/agent_v6.py; SHA=$V6_SHA ;;
  *) echo "unknown arm $NAME"; exit 2 ;;
esac
case "$CELL" in
  A) V=subject_shopper ;;
  B) V=race_like,subject_shopper ;;
  C) V=race48_contract,subject_shopper ;;
  D) V=race48_contract,shuffled_order,page_size_8,confused_shopper,subject_shopper ;;
  CE0) V=race48_contract,subject_shopper,checkout_events ;;
  K[2-6]) V=race48_contract,subject_shopper ;;
  KE[2-3]) V=race48_contract,subject_shopper,checkout_events ;;
  KL[2-3]) V=race48_contract,subject_shopper,several_lines,unit_counts ;;
  *) echo "unknown cell $CELL"; exit 2 ;;
esac
OUT=$OUT_ROOT/$CELL-$NAME-s$SEED
mkdir -p "$OUT_ROOT"
cd $ROOT
[ "$(git cat-file -t $BUILD 2>/dev/null)" = commit ] || { echo "no build commit"; exit 2; }
[ "$(sha256sum $P | cut -d' ' -f1)" = "$SHA" ] || { echo "$P is not the registered file"; exit 2; }
[ "$(git show $BUILD:$P | sha256sum | cut -d' ' -f1)" = "$SHA" ] || { echo "$P differs from its bytes at the build commit"; exit 2; }
export REPLICA_SHOPPER_SEED=$SEED
RUN=notes/xing-v2-vs-fork2-wesley-2026-12-14/scripts/run_xing.py
COMMON="--out $OUT --slots X0 --build $BUILD --path X0=$P --artifact X0=$SHA --key-file /home/anthony/.oro-openrouter-key --limit-usd $LIMIT --workers 1 --per-episode-calls 120"
case "$CELL" in
  KE*|KL*) python3 -I -B $RUN $COMMON --replica-basket ${CELL:2} --replica-variants $V > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
  K*) python3 -I -B $RUN $COMMON --replica-basket ${CELL#K} --replica-variants $V > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
  *)  python3 -I -B $RUN $COMMON --store-variants $V ${TASKS:+--tasks $TASKS} > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
esac
echo "$CELL-$NAME-s$SEED exit $? $(tail -1 $OUT_ROOT/$CELL-$NAME-s$SEED.log | cut -c1-200)"
