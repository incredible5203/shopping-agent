#!/usr/bin/env bash
# Run offline at the decision commit in private/oro with the original archives and peer inventory.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v60-plan
N=$(mktemp -d)
echo "Offline reports in $N"
archives=${ARCHIVES:-../../local-runs}
study(){
    local label=$1 script=$2
    shift 2
    python3 -IB -X pycache_prefix="$N/cache" "$script" "$@" > "$N/$label.json"
}
study sources "$P/trials-Codex.py" "$N"
for panel in art outdoor;do
    study "$panel" "$P/art-Codex.py" "$N" "$panel" u59 flat n e ne b p pr nep nepr
done
for label in trace confirm boundaries limits twins continuity;do
    study "$label" "$P/$label-Codex.py" "$N"
done
python3 -IB "$A/v59-build/team-Codex.py" "$N/arms/ne.py" "$N/public" > "$N/team.txt"
study build "$P/peer-Codex.py" "$N/features" "$N/arms/ne.py"
study gates "$A/v54-plan/gates-Codex.py" "$N/arms/ne.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid"
bash "$A/v59-plan/regression-Codex.sh" "$N" "$A/v59-plan" ne
study retention "$A/v59-plan/preserve-Codex.py" "$N" ne
study recorded "$P/recorded-Codex.py" "$N/arms/ne.py" "$archives/fork2-v29-2026-12-17/paid"
study keep "$A/v59-plan/keep-Codex.py" "$N" ne
study legacy "$A/v58-plan/legacy-Codex.py" "$N" ne
study audit "$P/audit-Codex.py" --working
python3 -IB - "$P" "$N" <<'PY'
from pathlib import Path
import json,sys
src,chosen=map(Path,sys.argv[1:])
for p in sorted(src.glob("*-Codex.json")):
    name=p.name.removesuffix("-Codex.json")
    assert json.loads(p.read_bytes())==json.loads((chosen/(name+".json")).read_bytes()),p
    print("Matched",p.name)
assert (src/"team-Codex.txt").read_bytes()==(chosen/"team.txt").read_bytes()
PY
