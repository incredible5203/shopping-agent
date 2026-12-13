#!/bin/bash
# run_suite.sh NAME AGENT_PATH OUTDIR : the 46-check suite of full_suite.sh/run_checks.sh, with the three
# child-spawning checks run from patched scratch copies that pass -B to their children.
NAME=$1; AG=$(realpath "$2"); OUT=$(realpath "$3"); P=/tmp/claude-1001/s/316611170844/scratchpad/v16wf/d1-code/suite/patched
mkdir -p "$OUT"
cd /work/_tensor/oro/private/oro
CAT=notes/qualifying-replica/data/catalogue.jsonl.gz
ONE="approval_proof authority_r1_r2 budgets caps ceiling d123_replay evidence finish finish_rule heard_named hearing_layer interview items nested_schemas no_wrong_decline order_gate overrule_strict pick_code picks plan_room process_steps purchase_validation refusals review_v10_cases review_v4_cases review_v5_cases review_v9_cases silent_search source_width step_wordings twin_keys twin_pair vocab_binding"
TWO="check_overrule choose_told decline_tasks decline_verify late_buy near_hold_cases reading"
pick() { case "$1" in authority_r1_r2|purchase_validation|review_v5_cases) echo $P/$1.py;; *) echo forks/fork_2/checks/$1.py;; esac; }
for c in $ONE; do timeout 1200 python3 -I -B $(pick $c) $AG > $OUT/$NAME.$c.out 2>&1; echo "exit $?" >> $OUT/$NAME.$c.out; done
for c in $TWO; do timeout 1200 python3 -I -B $(pick $c) $AG $CAT > $OUT/$NAME.$c.out 2>&1; echo "exit $?" >> $OUT/$NAME.$c.out; done
cd /work/_tensor/oro/private/oro/forks/fork_2
PW=/work/_tensor/oro/harvest/practice-world-2026-12-11/extracted
timeout 1200 python3 -I -B checks/brief_conflicts.py "$AG" $(ls -d eval/run2[5-9]* eval/run3* eval/run4*) > "$OUT/$NAME.brief_conflicts.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.brief_conflicts.out"
timeout 1200 python3 -I -B checks/cost_replay.py "$AG" eval/run37-f2v3-replica eval/run38-f2v3-longbasket4 eval/run50-f2v9-replica eval/run51-f2v9-longbasket4 > "$OUT/$NAME.cost_replay.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.cost_replay.out"
timeout 2400 python3 -I -B checks/lead_allocation.py "$AG" $PW eval/probe03-planner-v1-13/results.jsonl eval/probe04-planner-v2abc-13/results.jsonl --seeds 40 > "$OUT/$NAME.lead_allocation.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.lead_allocation.out"
timeout 2400 python3 -I -B checks/race_shopper.py "$AG" eval/probe03-planner-v1-13/results.jsonl $PW --seeds 40 > "$OUT/$NAME.race_shopper.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.race_shopper.out"
cd /work/_tensor/oro/private/oro
timeout 1200 python3 -I -B notes/fork2-v8-qualifying-defects-2026-12-11/scripts/settle_replay.py "$AG" > "$OUT/$NAME.settle_replay.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.settle_replay.out"
timeout 1200 python3 -I -B notes/review-fork2-v4-2026-12-11/scripts/decline_other_aisle.py "$AG" notes/qualifying-replica/data/catalogue.jsonl.gz > "$OUT/$NAME.decline_other_aisle.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.decline_other_aisle.out"
echo "$NAME done $(date -u +%H:%M)"
