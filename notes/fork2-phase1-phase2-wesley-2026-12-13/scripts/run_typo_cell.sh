#!/bin/bash
# One paid run of the misspelt-key condition (run_typos.py): an arm on one cell with one shopper seed.
# usage: run_typo_cell.sh OUT_ROOT BUILD ARM CELL SEED LIMIT_USD "TASK TASK ..."
#   ARM  ctl | a path=sha pair given as NAME:REPO_PATH:SHA256;  CELL  A | B  (as run_cell.sh)
# The key is read by the runner from the key file; it is never printed here.
set -u
ROOT=/work/_tensor/oro/private/oro
OUT_ROOT=$1; BUILD=$2; ARM=$3; CELL=$4; SEED=$5; LIMIT=$6; TASKS=$7
case "$ARM" in
  ctl) NAME=ctl; P=notes/fork2-phase1-phase2-wesley-2026-12-13/arms/control_sg.py; SHA=eb84ddfea7791295a4aeac8418fc98b8ac5d37073211ae3a21a65b361eeb2d6a ;;
  *)   NAME=${ARM%%:*}; REST=${ARM#*:}; P=${REST%%:*}; SHA=${REST#*:} ;;
esac
case "$CELL" in
  A) V=subject_shopper ;;
  B) V=race_like,subject_shopper ;;
  *) echo "unknown cell $CELL"; exit 2 ;;
esac
OUT=$OUT_ROOT/$CELL-$NAME-s$SEED
cd $ROOT
export REPLICA_SHOPPER_SEED=$SEED
python3 -I -B notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_typos.py --out $OUT --slots X0 --build $BUILD --path X0=$P --artifact X0=$SHA --key-file /home/wesley/.oro-openrouter-key --limit-usd $LIMIT --workers 1 --per-episode-calls 120 --store-variants $V --tasks $TASKS > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1
echo "$CELL-$NAME-s$SEED exit $? $(tail -1 $OUT_ROOT/$CELL-$NAME-s$SEED.log | cut -c1-200)"
