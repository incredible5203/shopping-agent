#!/usr/bin/env bash
# Compare the planned v60 program to the decision commit's original histories.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v60-plan
Q=$A/v59-plan
N=$1
archives=${ARCHIVES:-../../local-runs}
mkdir -p "$N"
if [[ ! -s "$N/sources.json" ]];then python3 -IB "$P/trials-Codex.py" "$N" >"$N/sources.json";fi
cmp "$P/sources-Codex.json" "$N/sources.json"
echo "a86a2ca20ca0ad947b711135d43070d5871153de70eeb2eba72c74c736c0c91a  $N/arms/ne.py"|sha256sum -c -
if [[ -f "$A/../agent_v60.py" ]];then cmp "$N/arms/ne.py" "$A/../agent_v60.py";fi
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
bash "$Q/regression-Codex.sh" "$N" "$Q" ne & pids+=("$!")
(study recorded "$P/recorded-Codex.py" "$N/arms/ne.py" "$archives/fork2-v29-2026-12-17/paid"
 study keep "$Q/keep-Codex.py" "$N" ne
 study legacy "$A/v58-plan/legacy-Codex.py" "$N" ne) & pids+=("$!")
study retention "$Q/preserve-Codex.py" "$N" ne & pids+=("$!")
(for label in art outdoor; do study "$label" "$P/art-Codex.py" "$N" "$label" u59 flat n e ne b p pr nep nepr; done
 for label in trace confirm boundaries limits twins continuity; do study "$label" "$P/$label-Codex.py" "$N"; done) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
python3 -IB - "$P" "$N" <<'PY'
from pathlib import Path
import sys,json
P,N=map(Path,sys.argv[1:])
for name in "sources art outdoor trace confirm boundaries limits twins continuity matrix controls preserve replay recorded keep legacy retention".split():
    assert json.loads((P/(name+"-Codex.json")).read_bytes())==json.loads((N/(name+".json")).read_bytes()),name
print("Matched the source manifest and 16 complete decision reports.")
PY
