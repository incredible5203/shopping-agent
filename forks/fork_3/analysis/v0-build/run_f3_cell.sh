#!/bin/bash
# One paid run of fork_3 v0 (agent_v0.py, frozen) on one cell of the condition matrix with one shopper seed: judges 3
# and 4 of the fork plan (notes/xing-v2-vs-fork2-wesley-2026-12-14/fork3-plan.md, section 7). It is Wesley's
# run_xing_cell.sh with three things changed: the file and commit (the frozen version), the arm's name, and the key
# file (Kevin's builder session's, passed by path; it is never printed). The cells and store variants are M0's.
# usage: run_f3_cell.sh OUT_ROOT CELL SEED LIMIT_USD ["TASK TASK ..."]
set -u
ROOT=/work/_tensor/oro/private/oro
BUILD=46de0dc6d50d5b7ef415c9e0e1e6bf8048f0ce20
P=forks/fork_3/agent_v0.py
SHA=45b23a83a874f0d857e669942f9a92734bf5cb456f11dd6dad8e5ac3aeb737b5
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
NAME=f3v0
OUT=$OUT_ROOT/$CELL-$NAME-s$SEED
mkdir -p "$OUT_ROOT"
cd $ROOT
export REPLICA_SHOPPER_SEED=$SEED
RUN=notes/xing-v2-vs-fork2-wesley-2026-12-14/scripts/run_xing.py
COMMON="--out $OUT --slots X0 --build $BUILD --path X0=$P --artifact X0=$SHA --key-file /root/.oro-openrouter-key --limit-usd $LIMIT --workers 1 --per-episode-calls 120"
case "$CELL" in
  K*) python3 -I -B $RUN $COMMON --replica-basket ${CELL#K} --replica-variants $V > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
  *)  python3 -I -B $RUN $COMMON --store-variants $V ${TASKS:+--tasks $TASKS} > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
esac
echo "$CELL-$NAME-s$SEED exit $? $(tail -1 $OUT_ROOT/$CELL-$NAME-s$SEED.log | cut -c1-200)"
