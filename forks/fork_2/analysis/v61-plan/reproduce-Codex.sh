#!/usr/bin/env bash
# Run in private/oro at the decision commit with the corresponding peer inventory and archives.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v61-plan
J=$(mktemp -d)
echo "Offline reports in $J"
archives=${ARCHIVES:-../../local-runs}
study(){
    local label=$1 path=$2
    shift 2
    python3 -IB -X pycache_prefix="$J/cache" "$path" "$@" > "$J/$label.json"
}
study sources "$P/trials-Codex.py" "$J"
study bakery "$A/v60-build/bakery-Codex.py" "$J" u60 s c e ce sc wide all q qr risk sce
for name in ceramics boundaries stores bills reserve schedule trace final;do
    study "$name" "$P/$name-Codex.py" "$J"
done
python3 -IB "$A/v59-build/team-Codex.py" "$J/arms/wce.py" "$J/public" > "$J/team.txt"
python3 -IB "$A/v59-build/builder-Codex.py" "$J/features" --prepare
study build "$A/v60-plan/peer-Codex.py" "$J/features" "$J/arms/wce.py"
study gates "$A/v54-plan/gates-Codex.py" "$J/arms/wce.py" "$J/gates-work" "$archives/fork2-v24-2026-12-17/paid"
bash "$A/v59-plan/regression-Codex.sh" "$J" "$A/v59-plan" wce
study retention "$A/v59-plan/preserve-Codex.py" "$J" wce
study recorded "$P/recorded-Codex.py" "$J/arms/wce.py" "$archives/fork2-v29-2026-12-17/paid"
study keep "$A/v59-plan/keep-Codex.py" "$J" wce
study legacy "$A/v58-plan/legacy-Codex.py" "$J" wce
study audit "$P/audit-Codex.py" --working
python3 -IB - "$P" "$J" <<'PY'
from pathlib import Path
import json,sys
src,actual=map(Path,sys.argv[1:])
for p in sorted(src.glob("*-Codex.json")):
    name=p.name.removesuffix("-Codex.json")
    assert json.loads(p.read_bytes())==json.loads((actual/(name+".json")).read_bytes()),p
    print("Matched",p.name)
assert (src/"team-Codex.txt").read_bytes()==(actual/"team.txt").read_bytes()
PY
