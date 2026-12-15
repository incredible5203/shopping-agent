#!/bin/bash
# One paid run of the fork_3 v4 + C arm (analysis/v4-build/agent_v4c.py at the v4 build commit) on one cell of the condition
# matrix with one shopper seed: the arm side of judge JC in build-log-agent-v4.md. It is v3's runner with the file,
# commit, SHA-256 and arm name changed. The key file is passed by path and never printed. The cells and store
# variants are M0's.
# usage: run_f3_cell.sh OUT_ROOT CELL SEED LIMIT_USD ["TASK TASK ..."]
set -u
ROOT=/work/_tensor/oro/private/oro
BUILD=6e4c3b73854dc7fa641fed9135e8d77c592dd7ed
P=forks/fork_3/analysis/v4-build/agent_v4c.py
SHA=0ccd55bfe8d822150b517dfbb09b8da3214e0eb8eaf16310145d3d110eef6b3e
OUT_ROOT=$1; CELL=$2; SEED=$3; LIMIT=$4
TASKS=${5:-}
case "$CELL" in
  A) V=subject_shopper ;;
  B) V=race_like,subject_shopper ;;
  C) V=race48_contract,subject_shopper ;;
  D) V=race48_contract,shuffled_order,page_size_8,confused_shopper,subject_shopper ;;
  K[2-6]) V=race48_contract,subject_shopper ;;
  *) echo "unknown cell $CELL"; exit 2 ;;
esac
NAME=f3v4c
OUT=$OUT_ROOT/$CELL-$NAME-s$SEED
mkdir -p "$OUT_ROOT"
cd $ROOT
export REPLICA_SHOPPER_SEED=$SEED
RUN=notes/xing-v2-vs-fork2-wesley-2026-12-14/scripts/run_xing.py
COMMON="--out $OUT --slots X0 --build $BUILD --path X0=$P --artifact X0=$SHA --key-file /home/anthony/.oro-openrouter-key --limit-usd $LIMIT --workers 1 --per-episode-calls 120"
case "$CELL" in
  K*) python3 -I -B $RUN $COMMON --replica-basket ${CELL#K} --replica-variants $V > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
  *)  python3 -I -B $RUN $COMMON --store-variants $V ${TASKS:+--tasks $TASKS} > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
esac
echo "$CELL-$NAME-s$SEED exit $? $(tail -1 $OUT_ROOT/$CELL-$NAME-s$SEED.log | cut -c1-200)"
