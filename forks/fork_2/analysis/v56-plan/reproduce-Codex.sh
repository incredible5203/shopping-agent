#!/usr/bin/env bash
# Run in private/oro at this decision commit with the archived local histories available.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v56-plan
N=$(mktemp -d)
echo "Offline reports in $N"
archives=${ARCHIVES:-../../local-runs}
probe(){
    local label=$1 script=$2
    shift 2
    python3 -IB -X pycache_prefix="$N/cache" "$P/$script-Codex.py" "$@" >"$N/$label.json"
}
probe sources trials "$N/arms"
cmp "$N/arms/u55.py" forks/fork_2/agent_v55.py
python3 -IB -c 'import json,sys;r=json.load(open(sys.argv[1]));k=r["selected"];print(json.dumps(dict(name=k,**r["trials"][k])))' "$N/sources.json" >"$N/selected.json"
python3 -IB "$A/v55-build/team-Codex.py" "$N/arms/c.py" "$N/public" >"$N/team.txt"
python3 -IB "$P/peer-Codex.py" "$N" --build-only
python3 -IB "$A/v54-plan/gates-Codex.py" "$N/arms/c.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid" >"$N/gates.json"
bash "$P/regression-Codex.sh" "$N"
probe recorded recorded "$N/arms/u55.py" "$archives/fork2-v29-2026-12-17/paid"
probe c-recorded recorded "$N/arms/c.py" "$archives/fork2-v29-2026-12-17/paid"
probe mixed mixed "$N" u55 p n pn c cp q cq
probe stores stores "$N" u55 c
for k in decisions transfer continuity fallback brief align;do probe "$k" "$k" "$N";done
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
