#!/usr/bin/env bash
# Compare structured evidence with conflicting interpretations on the same ledger.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v86-plan
q=$1
python3 -IB "$D/reinstatement-trial-Codex.py" "$q/arms/control.py" "$q/arms"
paths=("$q"/arms/{control,literal,pair,wide,blind}.py)
python3 -IB "$D/reinstatement-Codex.py" "${paths[@]}" > "$q/restore.log"
python3 -IB "$A/v85-reassessment/withdrawals-Codex.py" "${paths[@]}" > "$q/withdrawals.log"
python3 -IB - "$q" <<'PY'
from pathlib import Path
import json,sys
q=Path(sys.argv[1])
for k,f in [('restorations','restore'),('withdrawals','withdrawals')]:
    rows={s.split(' ',1)[0].split('.')[0]:json.loads(s.split(' ',1)[1]) for s in (q/(f+'.log')).read_text().splitlines()}
    assert len(rows)==5
    (q/(k+'.json')).write_text(json.dumps(rows,sort_keys=True))
PY
