#!/bin/bash
# One paid run of the misspelt-key condition (notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_typos.py):
# an arm on one cell with one shopper seed. It is run_typo_cell.sh of that folder with one change: the key file is
# named by KEY_FILE, which must be set (no default, so that no run starts on another session's key).
# usage: KEY_FILE=/path/to/key run_typo_cell_keyfile.sh OUT_ROOT BUILD ARM CELL SEED LIMIT_USD "TASK TASK ..."
#   ARM  a path and a hash given as NAME:REPO_PATH:SHA256;  CELL  A | B
# The key is read by the runner from the key file; it is never printed here.
set -u
: "${KEY_FILE:?set KEY_FILE to the key file of this session}"
ROOT=/work/_tensor/oro/private/oro
OUT_ROOT=$1; BUILD=$2; ARM=$3; CELL=$4; SEED=$5; LIMIT=$6; TASKS=$7
NAME=${ARM%%:*}; REST=${ARM#*:}; P=${REST%%:*}; SHA=${REST#*:}
case "$CELL" in
  A) V=subject_shopper ;;
  B) V=race_like,subject_shopper ;;
  *) echo "unknown cell $CELL"; exit 2 ;;
esac
OUT=$OUT_ROOT/$CELL-$NAME-s$SEED
cd $ROOT
export REPLICA_SHOPPER_SEED=$SEED
python3 -I -B notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_typos.py --out $OUT --slots X0 --build $BUILD --path X0=$P --artifact X0=$SHA --key-file "$KEY_FILE" --limit-usd $LIMIT --workers 1 --per-episode-calls 120 --store-variants $V --tasks $TASKS > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1
echo "$CELL-$NAME-s$SEED exit $? $(tail -1 $OUT_ROOT/$CELL-$NAME-s$SEED.log | cut -c1-200)"
