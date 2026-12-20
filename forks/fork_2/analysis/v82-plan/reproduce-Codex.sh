#!/usr/bin/env bash
# Run from private/oro with Python 3.12, local archives, loopback and the same peer inventory.
set -euo pipefail
p=forks/fork_2/analysis/v82-plan
q=$(mktemp -d)
echo "v82 trial workspace $q"
bash "$p/prepare-Codex.sh" "$q"
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py >"$q/store.log" 2>&1)
bash "$p/compare-Codex.sh" "$q" scoped
bash "$p/holds-Codex.sh" "$q"
python3 -IB "$p/../v73-plan/study-Codex.py" "$q" histories all verified > "$q/adverse-histories.json"
bash "$p/products-Codex.sh" "$q"
python3 -IB "$p/paths-Codex.py" "$q" >"$q/paths.json"
flags=()
if [[ ${1:-} == panels ]];then flags+=(--panels)
else bash "$p/checks-Codex.sh" "$q" scoped
fi
python3 -IB "$p/verify-Codex.py" "$q" "${flags[@]}" >"$q/audit.json"
for group in products paths outcomes;do cmp "$q/$group-Codex.json.xz" "$p/$group-Codex.json.xz";done
python3 -IB - "$q/audit.json" "$p/audit-Codex.json" <<'PY'
from pathlib import Path
import json,sys
new,old=[json.loads(Path(p).read_bytes())for p in sys.argv[1:]]
if 'retained'not in new:del old['retained']
assert new==old
PY
