#!/usr/bin/env bash
# Run in private/oro at the decision commit with the corresponding peer inventory and archives.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v68-plan
J=$(mktemp -d)
echo "Offline reports in $J"
archives=${ARCHIVES:-../../local-runs}
study(){
    local label=$1 path=$2
    shift 2
    python3 -IB -X pycache_prefix="$J/cache" "$path" "$@" > "$J/$label.json"
}
study sources "$P/trials-Codex.py" "$J" 2>"$J/layout.json"
for label in stores shelves rights questions postage permission joint finish senders fittings changes boundaries trace;do
    study "$label" "$P/$label-Codex.py" "$J"
done
study staging "$P/staging-Codex.py" "$J" u67 q d qd cost timing wide stay
study previous "$P/earlier-Codex.py" "$J"
python3 -IB "$A/v59-build/team-Codex.py" "$J/arms/qd.py" "$J/public" > "$J/team.txt"
python3 -IB "$A/v59-build/builder-Codex.py" "$J/features" --prepare
study build "$A/v60-plan/peer-Codex.py" "$J/features" "$J/arms/qd.py"
study gates "$A/v54-plan/gates-Codex.py" "$J/arms/qd.py" "$J/gates-work" "$archives/fork2-v24-2026-12-17/paid"
bash "$A/v59-plan/regression-Codex.sh" "$J" "$A/v59-plan" qd
study retention "$A/v59-plan/preserve-Codex.py" "$J" qd
study recorded "$P/recorded-Codex.py" "$J/arms/qd.py" "$archives/fork2-v29-2026-12-17/paid"
study keep "$A/v59-plan/keep-Codex.py" "$J" qd
study legacy "$A/v58-plan/legacy-Codex.py" "$J" qd
study residuals "$P/residuals-Codex.py" "$J"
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
