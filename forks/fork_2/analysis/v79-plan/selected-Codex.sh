#!/usr/bin/env bash
# Compare against matched records while independent technical checks run.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v79-plan
q=$1
arm=$2
ids=()
bash "$A/v77-plan/selected-Codex.sh" "$q" "$arm" >"$q/groups.log" 2>&1 & ids+=("$!")
bash "$A/v78-plan/extra-Codex.sh" "$q" "$arm" >"$q/extra.log" 2>&1 & ids+=("$!")
python3 -IB "$A/v73-plan/bookbinding-Codex.py" "$q" u72 v78 "$arm" >"$q/book-probe.json" 2>"$q/book-probe.log" & ids+=("$!")
python3 -IB "$J/preserved-Codex.py" "$q" "$arm" >"$q/preserved.log" 2>&1 & ids+=("$!")
status=0
for id in "${ids[@]}";do wait "$id"||status=1;done
test "$status" = 0
python3 -IB - "$q/review" "$arm" <<'PYQ'
from pathlib import Path
import sys,runpy,json
t=runpy.run_path('forks/fork_2/analysis/v78-plan/questions-Codex.py')
a=sys.argv[2]
q=Path(sys.argv[1]).parent
for mode in ('control','aqs'):
    rows=t['run'](a,mode)
    (q/f'quest-{a}-{mode}.json').write_text(json.dumps(rows,sort_keys=True))
PYQ
