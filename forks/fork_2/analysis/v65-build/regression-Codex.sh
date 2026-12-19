#!/usr/bin/env bash
# Run in private/oro, with a new working directory and matching archives.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v65-plan
Q=$A/v59-plan
C=$(cd "$(dirname "$0")" && pwd)
J=$1
archives=${ARCHIVES:-../../local-runs}
mkdir -p "$J"
N=$J/history
mkdir -p "$N"
python3 -IB "$P/trials-Codex.py" "$N" >"$N/sources.json"
cmp "$N/sources.json" "$P/sources-Codex.json"
cmp "$N/arms/u64.py" "$A/../agent_v64.py"
echo "3d3b9d4cd9d2911ea6c7d368cac646b8754c6d6c83a0d23b2493af6f931bb51a  $N/arms/vq.py" |sha256sum -c -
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
bash "$Q/regression-Codex.sh" "$N" "$Q" vq & pids+=("$!")
(study recorded "$P/recorded-Codex.py" "$N/arms/vq.py" "$archives/fork2-v29-2026-12-17/paid"
 study keep "$Q/keep-Codex.py" "$N" vq
 study legacy "$A/v58-plan/legacy-Codex.py" "$N" vq) & pids+=("$!")
study retention "$Q/preserve-Codex.py" "$N" vq & pids+=("$!")
study cancel "$P/cancel-Codex.py" "$N" & pids+=("$!")
(study previous "$P/earlier-Codex.py" "$N"
 study boundaries "$P/boundaries-Codex.py" "$N") & pids+=("$!")
(study winter "$P/winter-Codex.py" "$N"
 study fees "$P/fees-Codex.py" "$N"
 study events "$P/events-Codex.py" "$N") & pids+=("$!")
study stores "$P/stores-Codex.py" "$N" & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for label in trace residuals;do study "$label" "$P/$label-Codex.py" "$N";done
python3 -IB - "$P" "$J" <<'PY'
from pathlib import Path
import sys,json
p,j=map(Path,sys.argv[1:])
names="stores winter events fees cancel boundaries trace residuals previous matrix controls preserve replay recorded keep legacy retention".split()
for k in names:
    assert json.loads((j/"history"/(k+".json")).read_bytes())==json.loads((p/(k+"-Codex.json")).read_bytes()),k
report=dict(names=names,reports=len(names),sha256=json.loads((j/"history/sources.json").read_bytes())["trials"]["vq"]["sha256"])
(j/"history.json").write_text(json.dumps(report,sort_keys=True)+"\n")
print(report)
PY
