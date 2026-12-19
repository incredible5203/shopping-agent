#!/usr/bin/env bash
# Run in private/oro at the decision checkout. No network or paid runner.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v55-plan
N=$(mktemp -d)
echo "Offline reports in $N"
archives=${ARCHIVES:-../../local-runs}
python3 -IB "$P/trials-Codex.py" "$N/arms" >"$N/sources.json"
cmp "$N/arms/u54.py" forks/fork_2/agent_v54.py
python3 -IB -c 'import json,sys;r=json.load(open(sys.argv[1]));print(json.dumps(dict(name="ustnr",**r["trials"]["ustnr"])))' "$N/sources.json" >"$N/selected.json"
python3 -IB "$A/v54-build/team-Codex.py" "$N/arms/ustnr.py" "$N/public" >"$N/team.txt"
python3 -IB "$P/peer-Codex.py" "$N" --build-only
python3 -IB "$A/v54-plan/gates-Codex.py" "$N/arms/ustnr.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid" >"$N/gates.json"
bash "$P/regression-Codex.sh" "$N"
run_probe(){
    local label=$1 script=$2
    shift 2
    python3 -IB -X pycache_prefix="$N/cache" "$P/$script-Codex.py" "$N" "$@" >"$N/$label.json"
}
run_probe office stores office u54 d u s t n r a h b stn dstn dstnr ustn ustnr
run_probe cart stores cart u54 d a u dstn dstnr ustn ustnr
run_probe garden stores garden u54 d s t n r stn dstn dstnr ustn ustnr u j
run_probe travel stores travel u54 d u s t n r h a stn ds dstn dstnr ustn ustnr j
run_probe guards guards u54 d u s t n r g a h stn dstn dstnr ustn ustnr un
for key in paths prices limits continuity; do run_probe "$key" "$key"; done
python3 -IB "$P/audit-Codex.py" --working >"$N/audit.json"
python3 -IB - "$P" "$N" <<'PY'
import json,sys
from pathlib import Path
src,dst=map(Path,sys.argv[1:])
for p in sorted(src.glob("*-Codex.json")):
    found=dst/(p.name.removesuffix("-Codex.json")+".json")
    assert json.loads(p.read_bytes())==json.loads(found.read_bytes()),p
    print("Matched",p.name)
assert (src/"team-Codex.txt").read_bytes()==(dst/"team.txt").read_bytes()
PY
