#!/bin/bash
# The early-decline paid test (early-decline-root-cause-2026-12-15.md, section 9; approved by the user): replica baskets
# with race-sized observations. The cells use only opt-in variants that already exist in the shared replica, so no
# shared file is changed:
#   KW4, KW6  baskets of 4 or 6 goals: race48_contract,subject_shopper,page_size_8
#             (the basket cells K4/K6 of run_cell_v21.sh, with eight listings a page instead of four)
# Otherwise as forks/fork_2/analysis/v21-build/p2/run_cell_v21.sh. The arm file's SHA-256 is checked before the run.
# Set KEY_FILE in every paid block; this script refuses to run without it. The key is never printed here.
# usage: run_cell_ed.sh OUT_ROOT BUILD NAME:REPO_PATH:SHA256 CELL SEED LIMIT_USD
set -u
ROOT=/work/_tensor/oro/private/oro
OUT_ROOT=$1; BUILD=$2; ARM=$3; CELL=$4; SEED=$5; LIMIT=$6
NAME=${ARM%%:*}; REST=${ARM#*:}; P=${REST%%:*}; SHA=${REST#*:}
case "$CELL" in
  KW4) N=4; CALLS=120 ;;
  KW6) N=6; CALLS=160 ;;
  *) echo "unknown cell $CELL"; exit 2 ;;
esac
V=race48_contract,subject_shopper,page_size_8
cd $ROOT
[ "$(sha256sum $P | cut -d' ' -f1)" = "$SHA" ] || { echo "$P is not $SHA"; exit 2; }
OUT=$OUT_ROOT/$CELL-$NAME-s$SEED
export REPLICA_SHOPPER_SEED=$SEED
COMMON="--out $OUT --slots X0 --build $BUILD --path X0=$P --artifact X0=$SHA --key-file ${KEY_FILE:?set KEY_FILE to the key file of this session} --limit-usd $LIMIT --workers 1 --per-episode-calls $CALLS"
python3 -I -B notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_logged.py $COMMON --replica-basket $N --replica-variants $V > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1
echo "$CELL-$NAME-s$SEED exit $? $(tail -1 $OUT_ROOT/$CELL-$NAME-s$SEED.log | cut -c1-200)"
