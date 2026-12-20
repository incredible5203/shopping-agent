#!/usr/bin/env bash
# From private/oro with Python 3.12. The panels option omits the local paid archives and peer checks.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v81-plan
q=$(mktemp -d)
echo "Offline v81 proposals in $q"
bash "$J/prepare-Codex.sh" "$q"
bash "$J/compare-Codex.sh" "$q" bsqwch
python3 -IB "$J/links-Codex.py" "$q" > "$q/links.json"
cmp "$q/links.json" "$J/links-Codex.json"
flags=()
if [[ ${1:-} == panels ]];then flags+=(--panels)
else
    bash "$J/checks-Codex.sh" "$q" bsqwch
    python3 -IB "$J/cardigans-Codex.py" "$q" > "$q/cardigans.json"
    cmp "$q/cardigans.json" "$J/cardigans-Codex.json"
fi
python3 -IB "$J/verify-Codex.py" "$q" "${flags[@]}" >"$q/audit.json"
for group in products outcomes;do cmp "$q/$group-Codex.json.xz" "$J/$group-Codex.json.xz";done
python3 -IB - "$q/audit.json" "$J/audit-Codex.json" <<'PY'
from pathlib import Path
import sys,json
new,old=[json.loads(Path(p).read_bytes())for p in sys.argv[1:]]
if 'retained'not in new:del old['retained']
assert new==old
PY
python3 -IB "$J/verify-Codex.py" --archive
