#!/bin/bash
# run_checks.sh NAME AGENT_PATH OUTDIR : every one- or two-argument offline check of forks/fork_2/checks
NAME=$1; AG=$(realpath "$2"); OUT=$(realpath "$3")
cd "$(dirname "$(realpath "$0")")/../../../.."
CAT=notes/qualifying-replica/data/catalogue.jsonl.gz
ONE="approval_proof authority_r1_r2 budgets caps ceiling d123_replay evidence finish finish_rule heard_named hearing_layer interview items nested_schemas no_wrong_decline order_gate overrule_strict pick_code picks plan_room process_steps purchase_validation refusals review_v10_cases review_v4_cases review_v5_cases review_v9_cases silent_search source_width step_wordings twin_keys twin_pair vocab_binding"
TWO="check_overrule choose_told decline_tasks decline_verify late_buy near_hold_cases reading"
for c in $ONE; do timeout 1200 python3 -I -B forks/fork_2/checks/$c.py $AG > $OUT/$NAME.$c.out 2>&1; echo "exit $?" >> $OUT/$NAME.$c.out; done
for c in $TWO; do timeout 1200 python3 -I -B forks/fork_2/checks/$c.py $AG $CAT > $OUT/$NAME.$c.out 2>&1; echo "exit $?" >> $OUT/$NAME.$c.out; done
