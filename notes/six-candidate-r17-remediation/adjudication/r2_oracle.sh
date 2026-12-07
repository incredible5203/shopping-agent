#!/bin/bash
# R17 round 2: live-harness oracle capture on the working tree (must equal the round-2 current commit).
set -uo pipefail
R=/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication; D=$R/r2
cd /work/_tensor/oro/private/oro
rm -f $D/verdicts-live.jsonl
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps:$D:$PWD/tests ORO_PARITY_ARTIFACTS=0 R17_VERDICT_OUT=$D/verdicts-live.jsonl \
  timeout 5400 nice -n 10 python3 -m pytest -q -p verdict_capture17 -o cache_dir=$D/cache --basetemp=$D/tmp-pytest $(cat $R/oracle-files.txt) > $D/oracle-run.log 2>&1
echo EXIT $? >> $D/oracle-run.log
tail -3 $D/oracle-run.log
