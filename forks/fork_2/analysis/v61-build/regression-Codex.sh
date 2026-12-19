#!/usr/bin/env bash
# Compare the planned v61 program to the decision commit's original histories.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v61-plan
Q=$A/v59-plan
N=$1
archives=${ARCHIVES:-../../local-runs}
mkdir -p "$N"
if [[ ! -s "$N/sources.json" ]];then python3 -IB "$P/trials-Codex.py" "$N" >"$N/sources.json";fi
cmp "$P/sources-Codex.json" "$N/sources.json"
echo "8d19aa93a3545414b6234173d8b2e3dc4f239e732ea9f0749ef489e5ac237a55  $N/arms/wce.py"|sha256sum -c -
if [[ -f "$A/../agent_v61.py" ]];then cmp "$N/arms/wce.py" "$A/../agent_v61.py";fi
study(){
    local label=$1 path=$2
    shift 2
    python3 -IB -X pycache_prefix="$N/cache" "$path" "$@" > "$N/$label.json" 2> "$N/$label.err" || {
        tail -10 "$N/$label.err" >&2
        return 1
    }
    echo "Completed $label"
}
pids=()
bash "$Q/regression-Codex.sh" "$N" "$Q" wce & pids+=("$!")
(study recorded "$P/recorded-Codex.py" "$N/arms/wce.py" "$archives/fork2-v29-2026-12-17/paid"
 study keep "$Q/keep-Codex.py" "$N" wce
 study legacy "$A/v58-plan/legacy-Codex.py" "$N" wce) & pids+=("$!")
study retention "$Q/preserve-Codex.py" "$N" wce & pids+=("$!")
(study bakery "$A/v60-build/bakery-Codex.py" "$N" u60 s c e ce sc wide all q qr risk sce
 for label in ceramics boundaries stores bills reserve schedule trace final; do study "$label" "$P/$label-Codex.py" "$N"; done) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
python3 -IB - "$P" "$N" <<'PY'
from pathlib import Path
import sys,json
P,N=map(Path,sys.argv[1:])
for name in "sources bakery ceramics boundaries stores bills reserve schedule trace final matrix controls preserve replay recorded keep legacy retention".split():
    assert json.loads((P/(name+"-Codex.json")).read_bytes())==json.loads((N/(name+".json")).read_bytes()),name
print("Matched the source manifest and 17 complete decision reports.")
PY
