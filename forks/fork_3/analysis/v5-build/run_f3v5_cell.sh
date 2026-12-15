#!/bin/bash
# One paid run of fork_3 v5 (forks/fork_3/agent.py at its build commit, before freezing) or of its C arm
# (analysis/v5-build/agent_v5c.py) on one cell with one shopper seed: J3 + J4 and JC2 of build-log-agent-v5.md.
# v4's runner with the file, commit, hashes and arms changed, and JC2's repaired cells added. The key file is passed
# by path and never printed.
# usage: run_f3v5_cell.sh OUT_ROOT CELL SEED LIMIT_USD ARM ["TASK TASK ..."]     ARM: f3v5 | f3v5c
set -u
ROOT=/work/_tensor/oro/private/oro
BUILD=841ffd633c2d3bdb179ceeae763afb23a530636b
OUT_ROOT=$1; CELL=$2; SEED=$3; LIMIT=$4; NAME=$5
TASKS=${6:-}
case "$NAME" in
  f3v5)  P=forks/fork_3/agent.py; SHA=e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5 ;;
  f3v5c) P=forks/fork_3/analysis/v5-build/agent_v5c.py; SHA=06af8831574aebb398a355239ec575af8e2a909da16593c56c84160146ddfb2c ;;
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
  *) echo "unknown cell $CELL"; exit 2 ;;
esac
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
