#!/bin/bash
# One paid run of XING v2, unmodified, on one cell of the condition matrix with one shopper seed.
# usage: run_xing_cell.sh OUT_ROOT CELL SEED LIMIT_USD ["TASK TASK ..."]
#   CELL A B C D (one-item replica cells), K2 .. K6 (replica baskets); the cells are those of
#        ../fork2-phase1-phase2-wesley-2026-12-13/scripts/run_cell.sh, with the same store variants.
# The source is staged by the runner from the commit that archived it, by SHA-256; nothing is edited.
# The key is read by the runner from the key file; it is never printed here.
set -u
ROOT=/work/_tensor/oro/private/oro
BUILD=58ff7c3a727c288843f5bb83975443db07fcd9bf
P=winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py
SHA=85dc68342e607b389f90685a5d3fa10a155f230eadfd0094b2455f639269ca4e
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
NAME=xing2
OUT=$OUT_ROOT/$CELL-$NAME-s$SEED
mkdir -p "$OUT_ROOT"
cd $ROOT
export REPLICA_SHOPPER_SEED=$SEED
RUN=notes/xing-v2-vs-fork2-wesley-2026-12-14/scripts/run_xing.py
COMMON="--out $OUT --slots X0 --build $BUILD --path X0=$P --artifact X0=$SHA --key-file /home/wesley/.oro-openrouter-key --limit-usd $LIMIT --workers 1 --per-episode-calls 120"
case "$CELL" in
  K*) python3 -I -B $RUN $COMMON --replica-basket ${CELL#K} --replica-variants $V > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
  *)  python3 -I -B $RUN $COMMON --store-variants $V ${TASKS:+--tasks $TASKS} > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
esac
echo "$CELL-$NAME-s$SEED exit $? $(tail -1 $OUT_ROOT/$CELL-$NAME-s$SEED.log | cut -c1-200)"
