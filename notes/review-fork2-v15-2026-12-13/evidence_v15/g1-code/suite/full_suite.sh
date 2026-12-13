#!/bin/bash
# full_suite.sh NAME AGENT_PATH OUTDIR : every offline check of fork_2's build suite for one agent path.
# The 40 one- or two-argument checks (run_checks.sh), then the checks that need run directories, recorded plans
# or the practice pack, as in v13's suite. Agent-independent checks (subject_shopper, held_back_reveals) and checks
# needing plan-call files never recorded for fork_2 (hidden_needs, value_match) are not run.
NAME=$1; AG=$(realpath "$2"); OUT=$(realpath "$3"); HERE=$(dirname "$(realpath "$0")")
mkdir -p "$OUT"
bash "$HERE/run_checks.sh" "$NAME" "$AG" "$OUT"
cd /work/_tensor/oro/private/oro/forks/fork_2
P=/work/_tensor/oro/harvest/practice-world-2026-12-11/extracted
CAT=../../notes/qualifying-replica/data/catalogue.jsonl.gz
timeout 1200 python3 -I -B checks/brief_conflicts.py "$AG" $(ls -d eval/run2[5-9]* eval/run3* eval/run4*) > "$OUT/$NAME.brief_conflicts.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.brief_conflicts.out"
timeout 1200 python3 -I -B checks/cost_replay.py "$AG" eval/run37-f2v3-replica eval/run38-f2v3-longbasket4 eval/run50-f2v9-replica eval/run51-f2v9-longbasket4 > "$OUT/$NAME.cost_replay.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.cost_replay.out"
timeout 2400 python3 -I -B checks/lead_allocation.py "$AG" $P eval/probe03-planner-v1-13/results.jsonl eval/probe04-planner-v2abc-13/results.jsonl --seeds 40 > "$OUT/$NAME.lead_allocation.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.lead_allocation.out"
timeout 2400 python3 -I -B checks/race_shopper.py "$AG" eval/probe03-planner-v1-13/results.jsonl $P --seeds 40 > "$OUT/$NAME.race_shopper.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.race_shopper.out"
cd ../..
timeout 1200 python3 -I -B notes/fork2-v8-qualifying-defects-2026-12-11/scripts/settle_replay.py "$AG" > "$OUT/$NAME.settle_replay.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.settle_replay.out"
timeout 1200 python3 -I -B notes/review-fork2-v4-2026-12-11/scripts/decline_other_aisle.py "$AG" notes/qualifying-replica/data/catalogue.jsonl.gz > "$OUT/$NAME.decline_other_aisle.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.decline_other_aisle.out"
echo "$NAME done $(date -u +%H:%M)"
