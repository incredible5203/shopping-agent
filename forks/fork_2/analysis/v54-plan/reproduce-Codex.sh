#!/usr/bin/env bash
# Run in private/oro with the original peers and archived local runs.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v54-plan
N=${1:-$(mktemp -d)}
mkdir -p "$N"
test ! -e "$N/arms"
archives=${ARCHIVES:-../../local-runs}
compare_panel(){
    local label=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" >"$N/$label.json"
    python3 -IB -c 'import json,sys; assert json.load(open(sys.argv[1]))==json.load(open(sys.argv[2])),sys.argv[1]' "$N/$label.json" "$P/$label-Codex.json"
}
compare_panel sources "$P/trials-Codex.py" "$N/arms"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$N/arms"
compare_panel shops "$P/shops-Codex.py" "$N" u53 wpc wpce w p wp we wpe wc wce wt e room b pc
compare_panel final-shops "$P/shops-Codex.py" "$N" u53 wpcef wpef pf pcf wpf f
for key in operations edges transfer cross paths reasons controls;do
    compare_panel "$key" "$P/$key-Codex.py" "$N"
done
bash "$P/regression-Codex.sh" "$N"
bash "$P/subset-Codex.sh" "$N"
for key in matrix preserve replay pf-preserve pf-replay pf-controls;do
    python3 -IB -c 'import json,sys; assert json.load(open(sys.argv[1]))==json.load(open(sys.argv[2])),sys.argv[1]' "$N/$key.json" "$P/$key-Codex.json"
done
mkdir -p "$N/pf/arms"
cp "$N/arms/"{pf,u53}.py "$N/pf/arms/"
for arm in wpcef pf;do
    job=$N
    prefix=""
    if test "$arm" = pf;then job=$N/pf;prefix=pf-;fi
    python3 -IB -c 'import json,sys;print(json.dumps(dict(name=sys.argv[2],**json.load(open(sys.argv[1]))["trials"][sys.argv[2]])))' "$N/sources.json" "$arm" >"$job/selected.json"
    python3 -IB "$P/peer-Codex.py" "$job"
    cmp "$job/build.json" "$P/${prefix}build-Codex.json"
    compare_panel "${prefix}gates" "$P/gates-Codex.py" "$job/arms/$arm.py" "$job/gates-work" "$archives/fork2-v24-2026-12-17/paid"
done
compare_panel audit "$P/audit-Codex.py"
printf 'Verified trial directory %s\n' "$N"
