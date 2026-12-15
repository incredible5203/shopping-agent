#!/bin/bash
# suite_all.sh NAME AGENT_PATH OUTDIR : fork_2's whole offline suite for one agent file, in one run (v20 plan, I1;
# Wesley's v19 review, R4). It runs the 46 checks of analysis/v14-candidates/full_suite.sh unchanged, then the checks
# added since: v19's starved_loop.py and review_unread.py, the v19 builder's selfcheck_v19.py, and the v20 plan's
# end_path_cases.py. Every output is OUTDIR/NAME.CHECK.out with the exit status as its last line, so
# notes/fork2-v19-wesley-2026-12-14/scripts/suite_compare.sh compares two agents over all 50 checks.
set -u
NAME=$1; AG=$(realpath "$2"); OUT=$(realpath "$3"); HERE=$(dirname "$(realpath "$0")")
FORK=$(realpath "$HERE/../..")
mkdir -p "$OUT"
bash "$FORK/analysis/v14-candidates/full_suite.sh" "$NAME" "$AG" "$OUT"
cd "$FORK/../.."
for c in starved_loop review_unread end_path_cases; do
  timeout 1800 python3 -I -B "$FORK/checks/$c.py" "$AG" > "$OUT/$NAME.$c.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.$c.out"
done
timeout 1800 python3 -I -B "$FORK/analysis/v19-build/selfcheck_v19.py" "$AG" > "$OUT/$NAME.selfcheck_v19.out" 2>&1; echo "exit $?" >> "$OUT/$NAME.selfcheck_v19.out"
echo "$NAME all done $(date -u +%H:%M)"
