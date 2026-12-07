#!/bin/bash
# R17 round 4, tests side: verify the tree, build inputs, probe the carry from release-tests-5, first-pass re-adjudication.
set -uo pipefail
export PYTHONDONTWRITEBYTECODE=1
R=/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication; D=$R/r4
ROOT=/work/_tensor/oro/private/oro; P=$ROOT/notes/six-candidate-r17-remediation/paired; A=$ROOT/notes/six-candidate-r17-remediation/adjudication
cd $ROOT
CUR=$(python3 -c "import json;print(json.load(open('$P/release-tests-6/manifest.json'))['current_commit'])")
echo "release-tests-6 current: $CUR"
for f in implementations/{single_precision,multi_optimizer,mixed_adaptive}/{agent,alternate}.py; do
  a=$(sha256sum $f | cut -c1-64); b=$(git -c safe.directory=$PWD show $CUR:$f | sha256sum | cut -c1-64)
  [ "$a" = "$b" ] || { echo "TREE MISMATCH $f"; exit 2; }
done
cd $R && ./rN_prepare.sh r4 release-tests-6 release-historical-4 2>&1 | tail -4
cd $D && mkdir -p empty rows-tests rows-hist
nice python3 -I carry17rN.py tests $P/release-tests-5 $A/release-tests-5.json $P/release-tests-6 empty carry-probe-tests.json 4 | tail -16
nice python3 -I adjudicate_r4_tests.py carry-probe-tests.json rows-tests/verdicts-tests-r4.jsonl
