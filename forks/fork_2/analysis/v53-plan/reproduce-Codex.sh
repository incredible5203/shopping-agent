#!/usr/bin/env bash
# Run from private/oro in a fresh directory, with the original offline archives.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v53-plan
N=${1:-$(mktemp -d)}
mkdir -p "$N"
test ! -e "$N/arms"
archives=${ARCHIVES:-../../local-runs}
compare_panel(){
    local key=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" >"$N/$key.json"
    cmp "$N/$key.json" "$P/$key-Codex.json"
}
compare_panel sources "$P/trials-Codex.py" "$N/arms"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$N/arms"
compare_panel build "$A/v36-plan/checks-Codex.py" build "$N/arms" "$N/sources.json"
compare_panel gates "$A/v28-plan/gates-Codex.py" "$N/arms/as.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid"
compare_panel terms "$P/terms-Codex.py" "$N" u52 as s ap p a room
for k in dimensions questions authority cart restart paths sequence confirm;do
    compare_panel "$k" "$P/$k-Codex.py" "$N"
done
bash "$P/regression-Codex.sh" "$N"
compare_panel compare "$P/compare-Codex.py" "$N"
compare_panel audit "$P/audit-Codex.py"
if python3 -IB "$P/audit-Codex.py" --release >"$N/hold" 2>"$N/reason";then exit 1;fi
grep -Fx 'Unsafe payments and cart operations remain. Release blocked.' "$N/reason"
cmp "$N/hold" "$P/audit-Codex.json"
