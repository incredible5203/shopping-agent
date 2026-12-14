#!/bin/bash
# Four checks of fork_2's build suite that fork_checks.py leaves out because they need run records or live outside
# forks/fork_2/checks: brief_conflicts, cost_replay, settle_replay, decline_other_aisle. They only read.
# Each is run on a base file and on a candidate, on copies made in OUT_DIR (which must be outside the repository),
# with the arguments the builder's suite gives them (forks/fork_2/analysis/v14-candidates/full_suite.sh), and the two
# outputs are compared with the path of the agent file masked.
# usage: suite_extra.sh BASE_AGENT CANDIDATE_AGENT OUT_DIR
set -u
ROOT=/work/_tensor/oro/private/oro
BASE=$(realpath "$1"); CAND=$(realpath "$2"); OUT=$(realpath -m "$3")
case "$OUT" in "$ROOT"*) echo "the output folder must be outside the repository"; exit 2 ;; esac
mkdir -p "$OUT/base" "$OUT/cand" "$OUT/out"
cp "$BASE" "$OUT/base/"; cp "$CAND" "$OUT/cand/"
CAT=$ROOT/notes/qualifying-replica/data/catalogue.jsonl.gz
for side in base cand; do
  AG=$(ls "$OUT/$side"/*.py)
  cd "$ROOT/forks/fork_2"
  timeout 1200 python3 -I -B checks/brief_conflicts.py "$AG" $(ls -d eval/run2[5-9]* eval/run3* eval/run4*) > "$OUT/out/$side.brief_conflicts.out" 2>&1; echo "exit $?" >> "$OUT/out/$side.brief_conflicts.out"
  timeout 1200 python3 -I -B checks/cost_replay.py "$AG" eval/run37-f2v3-replica eval/run38-f2v3-longbasket4 eval/run50-f2v9-replica eval/run51-f2v9-longbasket4 > "$OUT/out/$side.cost_replay.out" 2>&1; echo "exit $?" >> "$OUT/out/$side.cost_replay.out"
  cd "$ROOT"
  timeout 1200 python3 -I -B notes/fork2-v8-qualifying-defects-2026-12-11/scripts/settle_replay.py "$AG" > "$OUT/out/$side.settle_replay.out" 2>&1; echo "exit $?" >> "$OUT/out/$side.settle_replay.out"
  timeout 1200 python3 -I -B notes/review-fork2-v4-2026-12-11/scripts/decline_other_aisle.py "$AG" "$CAT" > "$OUT/out/$side.decline_other_aisle.out" 2>&1; echo "exit $?" >> "$OUT/out/$side.decline_other_aisle.out"
done
echo "base      ${BASE#$ROOT/}"
echo "candidate ${CAND#$ROOT/}"
B=$(ls "$OUT/base"/*.py); C=$(ls "$OUT/cand"/*.py); SAME=0
for c in brief_conflicts cost_replay settle_replay decline_other_aisle; do
  if cmp -s <(sed "s#$B#AGENT#g" "$OUT/out/base.$c.out") <(sed "s#$C#AGENT#g" "$OUT/out/cand.$c.out"); then s="the same output"; SAME=$((SAME+1)); else s="DIFFERENT"; fi
  echo "$c: $s | base: $(grep -v '^exit' "$OUT/out/base.$c.out" | tail -1 | cut -c1-100) [$(tail -1 "$OUT/out/base.$c.out")]"
done
echo "checks run on both: 4; the same output: $SAME"
