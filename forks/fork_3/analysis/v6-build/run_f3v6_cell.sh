#!/bin/bash
# One paid run of the fork_3 v6 candidate (forks/fork_3/agent.py at its build commit, before freezing) or of its C arm
# (analysis/v6-build/agent_v6c.py) on one cell with one shopper seed: J5, CE1 and JC3 of build-log-agent-v6.md.
# v5's runner with the file, commit, hashes and arms read from analysis/v6-build/candidate.env (written at the build
# commit), and CE1's cells KE2 and KE3 (the K2 and K3 tasks with checkout_events) added. The key file is passed by path
# and never printed.
# usage: run_f3v6_cell.sh OUT_ROOT CELL SEED LIMIT_USD ARM ["TASK TASK ..."]     ARM: f3v6 | f3v6c
set -u
ROOT=/work/_tensor/oro/private/oro
source $ROOT/forks/fork_3/analysis/v6-build/candidate.env
OUT_ROOT=$1; CELL=$2; SEED=$3; LIMIT=$4; NAME=$5
TASKS=${6:-}
case "$NAME" in
  f3v6)  P=forks/fork_3/agent.py; SHA=$V6_SHA ;;
  f3v6c) P=forks/fork_3/analysis/v6-build/agent_v6c.py; SHA=$V6C_SHA ;;
  *) echo "unknown arm $NAME"; exit 2 ;;
esac
case "$CELL" in
  A) V=subject_shopper ;;
  B) V=race_like,subject_shopper ;;
  C) V=race48_contract,subject_shopper ;;
  D) V=race48_contract,shuffled_order,page_size_8,confused_shopper,subject_shopper ;;
  P) V=race48_contract,subject_shopper,list_names,pacing_half ;;
  N) V=race48_contract,subject_shopper,no_pacing ;;
  Dp) V=race48_contract,shuffled_order,page_size_8,confused_shopper,subject_shopper,list_names,pacing_half ;;
  K[2-6]) V=race48_contract,subject_shopper ;;
  KE[2-3]) V=race48_contract,subject_shopper,checkout_events ;;
  *) echo "unknown cell $CELL"; exit 2 ;;
esac
OUT=$OUT_ROOT/$CELL-$NAME-s$SEED
mkdir -p "$OUT_ROOT"
cd $ROOT
[ "$(git rev-parse HEAD)" = "$BUILD" ] || [ "$(git cat-file -t $BUILD)" = commit ] || { echo "no build commit"; exit 2; }
[ "$(sha256sum $P | cut -d' ' -f1)" = "$SHA" ] || { echo "$P is not the registered candidate"; exit 2; }
export REPLICA_SHOPPER_SEED=$SEED
RUN=notes/xing-v2-vs-fork2-wesley-2026-12-14/scripts/run_xing.py
COMMON="--out $OUT --slots X0 --build $BUILD --path X0=$P --artifact X0=$SHA --key-file /home/anthony/.oro-openrouter-key --limit-usd $LIMIT --workers 1 --per-episode-calls 120"
case "$CELL" in
  KE*) python3 -I -B $RUN $COMMON --replica-basket ${CELL#KE} --replica-variants $V > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
  K*) python3 -I -B $RUN $COMMON --replica-basket ${CELL#K} --replica-variants $V > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
  *)  python3 -I -B $RUN $COMMON --store-variants $V ${TASKS:+--tasks $TASKS} > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
esac
echo "$CELL-$NAME-s$SEED exit $? $(tail -1 $OUT_ROOT/$CELL-$NAME-s$SEED.log | cut -c1-200)"
