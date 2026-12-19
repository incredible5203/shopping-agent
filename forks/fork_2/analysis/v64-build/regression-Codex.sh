#!/usr/bin/env bash
# Run in private/oro, with a new working directory and matching archives.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v64-plan
Q=$A/v59-plan
C=$(cd "$(dirname "$0")" && pwd)
J=$1
archives=${ARCHIVES:-../../local-runs}
mkdir -p "$J"
N=$J/history
mkdir -p "$N"
if [[ ! -s "$J/sources.json" ]];then python3 -IB "$C/generate-Codex.py" "$J" > "$J/sources.json";fi
cmp "$J/sources.json" "$C/sources-Codex.json"
python3 -IB "$P/trials-Codex.py" "$N" >"$N/original.json" 2>"$N/layout.json"
cmp "$N/original.json" "$P/sources-Codex.json"
cmp "$N/layout.json" "$P/layout-Codex.json"
cmp "$N/arms/ack64.py" "$J/arms/ack64.py"
python3 -IB - "$J" "$N" <<'PY'
from pathlib import Path
import sys,json
j,n=map(Path,sys.argv[1:])
r=json.loads((n/"original.json").read_bytes())
r["trials"]["ack64"]=json.loads((j/"sources.json").read_bytes())["trials"]["clause"]
(n/"arms/ack64.py").write_bytes((j/"arms/clause.py").read_bytes())
(n/"sources.json").write_text(json.dumps(r,sort_keys=True)+"\n")
PY
echo "27e6285c0860c1533524479c543dc5e2125a305c93a1f60525fbcc9b6b00b2e0  $N/arms/ack64.py"|sha256sum -c -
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
bash "$Q/regression-Codex.sh" "$N" "$Q" ack64 & pids+=("$!")
(study recorded "$C/recorded-Codex.py" "$J/arms/clause.py" "$archives/fork2-v29-2026-12-17/paid"
 study keep "$Q/keep-Codex.py" "$N" ack64
 study legacy "$A/v58-plan/legacy-Codex.py" "$N" ack64) & pids+=("$!")
study retention "$Q/preserve-Codex.py" "$N" ack64 & pids+=("$!")
study cancellation "$P/cancellation-Codex.py" "$N" & pids+=("$!")
(study previous "$P/earlier-Codex.py" "$N"
 study boundaries "$P/boundaries-Codex.py" "$N") & pids+=("$!")
(study tea "$P/tea-Codex.py" "$N"
 study events "$P/events-Codex.py" "$N") & pids+=("$!")
study shops "$P/shops-Codex.py" "$N" & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for label in trace residuals;do study "$label" "$P/$label-Codex.py" "$N";done
python3 -IB - "$C" "$J" <<'PY'
from pathlib import Path
import json,sys,runpy
c,j=map(Path,sys.argv[1:])
result=runpy.run_path(str(c/"audit-Codex.py"))["histories"](j)
(j/"history.json").write_text(json.dumps(result,sort_keys=True)+"\n")
print(result)
PY
