#!/bin/bash
# v21's event cells (plan section 4, P1 and P2's own): v20-prep/run_cell_v20.sh with two cells added that use the replica's
# opt-in checkout_events (I10; checked by the fork_3 session, c17a329f7), and nothing else changed:
#   AE   the 30 one-item replica tasks: subject_shopper,checkout_events
#   KEn  baskets of n goals (2-6): race48_contract,subject_shopper,checkout_events
# The cells of run_cell_v20.sh:
#   KLn  baskets of n goals (2-6) whose shopper answers lists: race48_contract,subject_shopper,no_pacing,not_followed,tied_budgets,ask_rule
#   KPn  baskets of n goals whose shopper refuses a pair half the time: race48_contract,subject_shopper,list_names,pacing_half,not_followed,tied_budgets,ask_rule
# Set KEY_FILE in every paid block; this script refuses to run without it.
# usage: run_cell.sh OUT_ROOT BUILD ARM CELL SEED LIMIT_USD ["TASK TASK ..."]
#   ARM  ctl | v17 | a path=sha pair given as NAME:REPO_PATH:SHA256
#   CELL A B C D (one-item replica cells); E F (C and D with the pacing shopper counting listed properties only);
#        Am2 .. Fm4 (the same with a message budget of 2 or 4); K2 .. K6 (replica baskets of that many goals)
# The key is read by the runner from the key file; it is never printed here.
set -u
ROOT=/work/_tensor/oro/private/oro
OUT_ROOT=$1; BUILD=$2; ARM=$3; CELL=$4; SEED=$5; LIMIT=$6
case "$ARM" in
  ctl) NAME=ctl; P=notes/fork2-phase1-phase2-wesley-2026-12-13/arms/control_sg.py; SHA=eb84ddfea7791295a4aeac8418fc98b8ac5d37073211ae3a21a65b361eeb2d6a ;;
  v17) NAME=v17; P=forks/fork_2/agent_v17.py; SHA=2b23198ad586b55e19b5de27902d1259aa18056c1531c4b015fb98a59c0889a9 ;;
  *)   NAME=${ARM%%:*}; REST=${ARM#*:}; P=${REST%%:*}; SHA=${REST#*:} ;;
esac
TASKS=${7:-}
BASE=$CELL
case "$CELL" in
  [A-F]m[0-9]) BASE=${CELL%m*}; export REPLICA_MESSAGE_BUDGET=${CELL#*m} ;;
esac
case "$BASE" in
  A) V=subject_shopper ;;
  B) V=race_like,subject_shopper ;;
  C) V=race48_contract,subject_shopper ;;
  D) V=race48_contract,shuffled_order,page_size_8,confused_shopper,subject_shopper ;;
  E) V=race48_contract,subject_shopper; export REPLICA_PACING_COUNT=listed ;;
  F) V=race48_contract,shuffled_order,page_size_8,confused_shopper,subject_shopper; export REPLICA_PACING_COUNT=listed ;;
  K[2-6]) V=race48_contract,subject_shopper ;;
  AE) V=subject_shopper,checkout_events ;;
  KE[2-6]) V=race48_contract,subject_shopper,checkout_events ;;
  KL[2-6]) V=race48_contract,subject_shopper,no_pacing,not_followed,tied_budgets,ask_rule ;;
  KP[2-6]) V=race48_contract,subject_shopper,list_names,pacing_half,not_followed,tied_budgets,ask_rule ;;
  *) echo "unknown cell $CELL"; exit 2 ;;
esac
OUT=$OUT_ROOT/$CELL-$NAME-s$SEED
CALLS=120                       # the runner's bound on an episode's model calls; the agent's own grows by 16 an item
case "$CELL" in K5|K6|KL5|KL6|KP5|KP6|KE5|KE6) CALLS=160 ;; esac
cd $ROOT
export REPLICA_SHOPPER_SEED=$SEED
COMMON="--out $OUT --slots X0 --build $BUILD --path X0=$P --artifact X0=$SHA --key-file ${KEY_FILE:?set KEY_FILE to the key file of this session} --limit-usd $LIMIT --workers 1 --per-episode-calls $CALLS"
case "$CELL" in
  K*) N=${CELL##*[A-Z]}; python3 -I -B notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_logged.py $COMMON --replica-basket $N --replica-variants $V > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
  *)  python3 -I -B notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_logged.py $COMMON --store-variants $V ${TASKS:+--tasks $TASKS} > $OUT_ROOT/$CELL-$NAME-s$SEED.log 2>&1 ;;
esac
echo "$CELL-$NAME-s$SEED exit $? $(tail -1 $OUT_ROOT/$CELL-$NAME-s$SEED.log | cut -c1-200)"
