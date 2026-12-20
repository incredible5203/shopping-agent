#!/usr/bin/env bash
# From private/oro at the decision commit, with the matching archived records and peer inventory.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v73-plan
arm=bpqcsr
K=$(mktemp -d)
echo "Offline evidence in $K"
archives=${ARCHIVES:-../../local-runs}
study(){
    local label=$1 path=$2
    shift 2
    python3 -IB -X pycache_prefix="$K/cache" "$path" "$@" > "$K/$label.json"
}
study sources "$P/trials-Codex.py" "$K" 2>"$K/layout.json"
study inventory "$P/inventory-Codex.py"
study source "$P/source-Codex.py"
study guards "$P/guards-Codex.py" "$K" "$arm"
study observe "$P/observe-Codex.py" "$K" u72 "$arm"
study isolated "$P/study-Codex.py" "$K" histories focal u72 layout b p q c bp bpq bpqc "$arm" pqcsr permanent clear
study histories "$P/study-Codex.py" "$K" histories all "$arm"
study adjacent "$P/study-Codex.py" "$K" histories adjacent u72 b p "$arm"
study contacts "$P/study-Codex.py" "$K" contacts all "$arm"
study contactarms "$P/study-Codex.py" "$K" contacts all u72 b p r bpqc
study packets "$P/study-Codex.py" "$K" shops aquarium,labels u72 s r sr "$arm" pqcsr a broad fee
study stores "$P/study-Codex.py" "$K" shops all "$arm"
study supplies "$P/billing-Codex.py" "$K" u72 r "$arm" fee a
study bookbinding "$P/bookbinding-Codex.py" "$K" u72 b p q c bpqc "$arm" permanent clear
study dependencies "$P/dependencies-Codex.py" "$K" "$arm"
study recorded "$P/recorded-Codex.py" "$K/arms/$arm.py" "$archives/fork2-v29-2026-12-17/paid"
python3 -IB "$A/v59-build/team-Codex.py" "$K/arms/$arm.py" "$K/public" > "$K/team.txt"
python3 -IB "$A/v59-build/builder-Codex.py" "$K/features" --prepare
study build "$A/v71-plan/peer-Codex.py" "$K/features" "$K/arms/$arm.py"
study gates "$A/v54-plan/gates-Codex.py" "$K/arms/$arm.py" "$K/gates-$arm" "$archives/fork2-v24-2026-12-17/paid"
cp "$K/sources.json" "$K/trials.json"
python3 -IB - "$K" <<'PY'
from pathlib import Path
import json,sys,runpy
k=Path(sys.argv[1])
T=runpy.run_path("forks/fork_2/analysis/v71-plan/trials-Codex.py")
data=json.loads((k/'sources.json').read_bytes())
for name,src in (("base",T["B"]["control"]()),("u58",Path("forks/fork_2/agent_v58.py").read_text())):
    raw=src.encode()
    (k/"arms"/(name+".py")).write_bytes(raw)
    data['trials'][name]=dict(bytes=len(raw),room=899999-len(raw),sha256=T['H'](src))
(k/'append.tmp').write_text(json.dumps(data,sort_keys=True))
(k/'append.tmp').replace(k/'sources.json')
PY
bash "$A/v59-plan/regression-Codex.sh" "$K" "$A/v59-plan" "$arm"
cp "$K/trials.json" "$K/sources.json"
study audit "$P/audit-Codex.py"
python3 -IB - "$P" "$K" <<'PY'
from pathlib import Path
import json,sys
src,actual=map(Path,sys.argv[1:])
for p in sorted(src.glob("*-Codex.json")):
    name=p.name.removesuffix("-Codex.json")
    assert json.loads(p.read_bytes())==json.loads((actual/(name+".json")).read_bytes()),p
    print("Matched",p.name)
assert (src/"team-Codex.txt").read_bytes()==(actual/"team.txt").read_bytes()
PY
