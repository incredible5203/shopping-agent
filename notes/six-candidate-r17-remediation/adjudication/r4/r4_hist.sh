#!/bin/bash
# R17 round 4, historical side: inputs, carry probe from release-historical-3, round-diff, classification, first-pass re-adjudication.
set -uo pipefail
export PYTHONDONTWRITEBYTECODE=1
R=/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication; D=$R/r4
ROOT=/work/_tensor/oro/private/oro; P=$ROOT/notes/six-candidate-r17-remediation/paired; A=$ROOT/notes/six-candidate-r17-remediation/adjudication
cd $R && ./rN_prepare.sh r4 release-tests-6 release-historical-4 2>&1 | tail -3
cd $D && mkdir -p empty rows-hist
nice python3 -I carry17rN.py historical $P/release-historical-3 $A/release-historical-3.json $P/release-historical-4 empty carry-probe-hist.json 4 | tail -18
nice python3 -I hepdiff17N.py $P/release-historical-3 $P/release-historical-4 hepdiff.json | head -3
nice python3 -I hclass17N.py $P/release-historical-3 $P/release-historical-4 carry-probe-hist.json hepdiff.json hclass.json | head -3
nice python3 -I adjudicate_r4_hist.py rows-hist/verdicts-hist-r4.jsonl
