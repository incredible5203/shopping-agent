#!/usr/bin/env bash
# Replay the final physical v63 program using the historical study's arm labels.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v63-plan
Q=$A/v59-plan
C=$(cd "$(dirname "$0")" && pwd)
J=$1
N=$J/history
archives=${ARCHIVES:-../../local-runs}
mkdir -p "$J" "$N"
if [[ ! -s "$J/sources.json" ]];then python3 -IB "$C/generate-Codex.py" "$J" > "$J/sources.json";fi
cmp "$J/sources.json" "$C/sources-Codex.json"
python3 -IB "$P/trials-Codex.py" "$N" >"$N/original.json"
cmp "$N/original.json" "$P/sources-Codex.json"
cmp "$N/arms/scope.py" "$J/arms/scope.py"
python3 -IB - "$J" "$N" <<'PY'
from pathlib import Path
import sys,json
j,n=map(Path,sys.argv[1:])
r=json.loads((n/"original.json").read_bytes())
r["trials"]["scope"]=json.loads((j/"sources.json").read_bytes())["trials"]["cited"]
(n/"arms/scope.py").write_bytes((j/"arms/cited.py").read_bytes())
(n/"sources.json").write_text(json.dumps(r,sort_keys=True)+"\n")
PY
echo "f3777f6439fe4204138d4d187952df7a705c5b8097af126c6f19ebc26280a047  $N/arms/scope.py"|sha256sum -c -
study(){
    local label=$1 path=$2
    shift 2
    python3 -IB -X pycache_prefix="$J/cache" "$path" "$@" > "$N/$label.json" 2> "$N/$label.err" || {
        tail -10 "$N/$label.err" >&2
        return 1
    }
    echo "Completed $label"
}
pids=()
bash "$Q/regression-Codex.sh" "$N" "$Q" scope & pids+=("$!")
(study recorded "$C/recorded-Codex.py" "$J/arms/cited.py" "$archives/fork2-v29-2026-12-17/paid"
 study keep "$Q/keep-Codex.py" "$N" scope
 study legacy "$A/v58-plan/legacy-Codex.py" "$N" scope) & pids+=("$!")
study retention "$Q/preserve-Codex.py" "$N" scope & pids+=("$!")
(study previous "$P/earlier-Codex.py" "$N"
 for label in retry boundaries;do study "$label" "$P/$label-Codex.py" "$N";done) & pids+=("$!")
(study answers "$P/answers-Codex.py" "$N"
 for label in contracts mixed;do study "$label" "$P/$label-Codex.py" "$N";done) & pids+=("$!")
study panels "$P/panels-Codex.py" "$N" & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for label in trace residuals;do study "$label" "$P/$label-Codex.py" "$N";done
python3 -IB - "$C" "$J" <<'PY'
from pathlib import Path
import runpy,sys
c,j=map(Path,sys.argv[1:])
import json
result=runpy.run_path(str(c/"audit-Codex.py"))["histories"](j)
(j/"history.json").write_text(json.dumps(result,sort_keys=True)+"\n")
print(result)
PY
