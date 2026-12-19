#!/usr/bin/env bash
# Compare the planned v62 program to the decision commit's original histories.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v62-plan
Q=$A/v59-plan
N=$1
archives=${ARCHIVES:-../../local-runs}
mkdir -p "$N"
if [[ ! -s "$N/sources.json" ]];then python3 -IB "$P/trials-Codex.py" "$N" >"$N/sources.json";fi
cmp "$P/sources-Codex.json" "$N/sources.json"
echo "61467000c52916e7d24db6be00dfe5eb35723c427725cfb91b50d1966c94365c  $N/arms/am.py"|sha256sum -c -
if [[ -f "$A/../agent_v62.py" ]];then cmp "$N/arms/am.py" "$A/../agent_v62.py";fi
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
bash "$Q/regression-Codex.sh" "$N" "$Q" am & pids+=("$!")
(study recorded "$P/recorded-Codex.py" "$N/arms/am.py" "$archives/fork2-v29-2026-12-17/paid"
 study keep "$Q/keep-Codex.py" "$N" am
 study legacy "$A/v58-plan/legacy-Codex.py" "$N" am) & pids+=("$!")
study retention "$Q/preserve-Codex.py" "$N" am & pids+=("$!")
(for name in sewing plain strict;do study "$name" "$P/loomshop-Codex.py" "$N" "$name" u61 a m broad note amnote am;done
 for label in previous boundaries retry trace;do study "$label" "$P/$label-Codex.py" "$N";done) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
python3 -IB - "$P" "$N" <<'PY'
from pathlib import Path
import sys,json
P,N=map(Path,sys.argv[1:])
for name in "sources sewing plain strict previous boundaries retry trace matrix controls preserve replay recorded keep legacy retention".split():
    assert json.loads((P/(name+"-Codex.json")).read_bytes())==json.loads((N/(name+".json")).read_bytes()),name
print("Matched the source manifest and 15 complete decision reports.")
PY
