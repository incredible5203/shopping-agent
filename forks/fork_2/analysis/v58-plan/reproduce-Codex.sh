#!/usr/bin/env bash
# From private/oro at the decision commit. All calls are offline.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v58-plan
N=$(mktemp -d)
echo "Offline reports in $N"
archives=${ARCHIVES:-../../local-runs}
probe(){
    local label=$1 script=$2
    shift 2
    python3 -IB -X pycache_prefix="$N/cache" "$P/$script-Codex.py" "$@" >"$N/$label.json"
}
probe sources trials "$N/arms" --working
cmp "$N/arms/u57.py" forks/fork_2/agent_v57.py
python3 -IB -c 'import json,sys;r=json.load(open(sys.argv[1]));k="bct";print(json.dumps(dict(name=k,**r["trials"][k])))' "$N/sources.json" >"$N/selected.json"
python3 -IB "$A/v57-build/team-Codex.py" "$N/arms/bct.py" "$N/public" >"$N/team.txt"
python3 -IB "$P/peer-Codex.py" "$N" --build-only
python3 -IB "$A/v54-plan/gates-Codex.py" "$N/arms/bct.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid" >"$N/gates.json"
bash "$P/regression-Codex.sh" "$N" "$P" bct
probe wide-controls controls "$N" abct
probe keep keep "$N" bct
probe legacy legacy "$N" bct
probe recorded recorded "$N/arms/bct.py" "$archives/fork2-v29-2026-12-17/paid"
probe capacity capacity "$N"
for key in bills dialogue;do
    probe "$key" "$key" "$N" u57 a b c t ab ac bc bt ct abc abct bct
done
probe paths paths "$N" u57 t bc abct bct
probe boundaries boundaries "$N" u57 a b t ab c abt abct bct
probe reserve reserve "$N" u57 a b c abct bct
probe causes causes "$N" u57 abct bct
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
