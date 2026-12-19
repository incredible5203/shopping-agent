#!/usr/bin/env bash
# Run offline from private/oro at the decision commit with the historical archives mounted.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v59-plan
N=$(mktemp -d)
echo "Offline reports in $N"
archives=${ARCHIVES:-../../local-runs}
O=$N/trials
U=$N/pick
Q=$N/recheck
D=$N/parts
mkdir -p "$U" "$Q" "$D"
probe(){
    local file=$1 script=$2
    shift 2
    python3 -IB -X pycache_prefix="$U/cache" "$P/$script-Codex.py" "$@" > "$file.json"
}
bash "$P/probes-Codex.sh" "$O"
for name in allowance semantic boundaries;do probe "$O/$name" "$name" "$O";done
probe "$O/lifecycle" lifecycle
probe "$Q/sources" recheck "$Q" --make
probe "$Q/recheck" recheck "$Q"
probe "$D/sources" components "$D" --make
probe "$D/components" components "$D"
probe "$U/sources" selection "$U" --make
probe "$U/selection" selection "$U"
for name in remaining plain;do probe "$U/$name" "$name" "$U";done
for name in outdoor trace experiments;do probe "$U/$name" "$name" "$U" u58 gf;done
python3 -IB -c 'import json,sys;r=json.load(open(sys.argv[1]));k="gf";print(json.dumps(dict(name=k,**r["trials"][k])))' "$U/sources.json" >"$U/selected.json"
python3 -IB "$A/v58-build/team-Codex.py" "$U/arms/gf.py" "$N/public" >"$U/team.txt"
probe "$U/peer" peer "$U" --build-only
python3 -IB "$A/v54-plan/gates-Codex.py" "$U/arms/gf.py" "$U/gates-work" "$archives/fork2-v24-2026-12-17/paid" >"$U/gates.json"
bash "$P/regression-Codex.sh" "$U" "$P" gf
probe "$U/retention" preserve "$U" gf
probe "$U/recorded" recorded "$U/arms/gf.py" "$archives/fork2-v29-2026-12-17/paid"
probe "$U/keep" keep "$U" gf
python3 -IB -X pycache_prefix="$U/cache" "$A/v58-plan/legacy-Codex.py" "$U" gf >"$U/legacy.json"
probe "$U/audit" audit --working
python3 -IB - "$P" "$O" "$Q" "$D" "$U" <<'PY'
from pathlib import Path
import json,sys
src,original,recheck,parts,chosen=map(Path,sys.argv[1:])
for p in sorted(src.glob("*-Codex.json")):
    name=p.name.removesuffix("-Codex.json")
    folder=chosen
    if name in "outdoor trace experiments cart lifecycle allowance semantic boundaries sources".split():folder=original
    elif name.startswith("recheck"):folder=recheck
    elif name.startswith("components"):folder=parts
    name=name.split("-")[-1]
    result=folder/(name+".json")
    assert json.loads(p.read_bytes())==json.loads(result.read_bytes()),p
    print("Matched",p.name)
assert (src/"team-Codex.txt").read_bytes()==(chosen/"team.txt").read_bytes()
PY
