#!/usr/bin/env bash
# From private/oro at this decision commit. All comparisons use local, pre-existing records.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v57-plan
N=$(mktemp -d)
echo "Offline reports in $N"
archives=${ARCHIVES:-../../local-runs}
probe(){
    local label=$1 script=$2
    shift 2
    python3 -IB -X pycache_prefix="$N/cache" "$P/$script-Codex.py" "$@" >"$N/$label.json"
}
probe sources trials "$N/arms" --working
cmp "$N/arms/u56.py" forks/fork_2/agent_v56.py
python3 -IB -c 'import json,sys;r=json.load(open(sys.argv[1]));k="kp";print(json.dumps(dict(name=k,**r["trials"][k])))' "$N/sources.json" >"$N/selected.json"
python3 -IB "$A/v56-build/team-Codex.py" "$N/arms/kp.py" "$N/public" >"$N/team.txt"
python3 -IB "$P/peer-Codex.py" "$N" --build-only
python3 -IB "$A/v54-plan/gates-Codex.py" "$N/arms/kp.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid" >"$N/gates.json"
bash "$P/regression-Codex.sh" "$N"
probe recorded recorded "$N/arms/kp.py" "$archives/fork2-v29-2026-12-17/paid"
probe products products "$N" u56 n h d m mn kp kpn kpmn a kpna
probe cross cross "$N" u56 k p kp n kn pn kpn h d m mn kpmn x kpx l
probe stores stores "$N" u56 k p kp n kpn x kpx l
for k in trace reading keep rights clauses refresh waiver revisions;do probe "$k" "$k" "$N";done
probe audit audit
python3 -IB - "$P" "$N" <<'PY'
from pathlib import Path
import json,sys
src,work=map(Path,sys.argv[1:])
for p in sorted(src.glob("*-Codex.json")):
    generated=work/(p.name.removesuffix("-Codex.json")+".json")
    assert json.loads(p.read_bytes())==json.loads(generated.read_bytes()),p
    print("Matched",p.name)
assert (src/"team-Codex.txt").read_bytes()==(work/"team.txt").read_bytes()
PY
