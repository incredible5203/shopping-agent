#!/usr/bin/env bash
# From private/oro with Python 3.12. The panels option omits the local paid archives and peer checks.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v80-plan
q=$(mktemp -d)
echo "Offline v80 proposals in $q"
bash "$J/prepare-Codex.sh" "$q"
bash "$J/screen-Codex.sh" "$q"
python3 -IB "$J/boundaries-Codex.py" "$q" v79 ftnvp replace
bash "$A/v79-plan/selected-Codex.sh" "$q" ftnvp
bash "$J/basket-Codex.sh" "$q"
python3 -IB "$J/traces-Codex.py" "$q/review"
python3 -IB "$J/details-Codex.py" "$q/review" >"$q/disclosures.json"
python3 -IB "$J/schema-Codex.py" "$q" v79 parse reconcile ftnvp >"$q/schema.json"
python3 -IB "$J/facts-Codex.py" "$q" >"$q/facts.json"
flags=()
if [[ ${1:-} == panels ]];then flags+=(--panels)
else bash "$J/checks-Codex.sh" "$q" ftnvp
fi
python3 -IB "$J/verify-Codex.py" "$q" "${flags[@]}" >"$q/audit.json"
for group in mixed outcomes;do cmp "$q/$group-Codex.json.xz" "$J/$group-Codex.json.xz";done
python3 -IB - "$q/audit.json" "$J/audit-Codex.json" <<'PY'
from pathlib import Path
import sys,json
new,old=[json.loads(Path(p).read_bytes())for p in sys.argv[1:]]
if 'retained'not in new:del old['retained']
assert new==old
PY
python3 -IB "$J/verify-Codex.py" --archive
