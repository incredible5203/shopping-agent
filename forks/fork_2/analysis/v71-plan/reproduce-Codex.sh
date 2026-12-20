#!/usr/bin/env bash
# Run in private/oro at the decision commit with the corresponding peer inventory and archives.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v71-plan
arm=hcwnasbt
J=$(mktemp -d)
echo "Offline reports in $J"
archives=${ARCHIVES:-../../local-runs}
study(){
    local label=$1 path=$2
    shift 2
    python3 -IB -X pycache_prefix="$J/cache" "$path" "$@" > "$J/$label.json"
}
study sources "$P/trials-Codex.py" "$J" 2>"$J/layout.json"
study map "$P/map-Codex.py"
study source "$P/source-Codex.py" "$J"
for label in stores residuals recheck guards trace ledger events own follow;do
    study "$label" "$P/$label-Codex.py" "$J" "$arm"
done
study rights "$P/rights-Codex.py" "$J" all u70 "$arm"
study isolated "$P/rights-Codex.py" "$J" test u70 layout shared h c w n a hc hcw hcwn hcwna narrow stale loose "$arm"
study mills "$P/mills-Codex.py" "$J" u70 "$arm" s b t sb sbt blanket
study focused "$A/v70-plan/focused-Codex.py" "$J" "$arm"
for label in rail retained;do
    study "$label" "$A/v69-plan/$label-Codex.py" "$J" "$arm"
done
python3 -IB "$A/v59-build/team-Codex.py" "$J/arms/$arm.py" "$J/public" > "$J/team.txt"
python3 -IB "$A/v59-build/builder-Codex.py" "$J/features" --prepare
study build "$P/peer-Codex.py" "$J/features" "$J/arms/$arm.py"
study gates "$A/v54-plan/gates-Codex.py" "$J/arms/$arm.py" "$J/gates-work" "$archives/fork2-v24-2026-12-17/paid"
bash "$A/v59-plan/regression-Codex.sh" "$J" "$A/v59-plan" "$arm"
study retention "$A/v59-plan/preserve-Codex.py" "$J" "$arm"
study recorded "$P/recorded-Codex.py" "$J/arms/$arm.py" "$archives/fork2-v29-2026-12-17/paid"
study keep "$A/v59-plan/keep-Codex.py" "$J" "$arm"
study legacy "$A/v58-plan/legacy-Codex.py" "$J" "$arm"
study audit "$P/audit-Codex.py"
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
