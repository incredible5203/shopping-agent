#!/usr/bin/env bash
# From private/oro with the historical Git objects and offline recordings available.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
P=$A/v52-plan
Q=$A/v47-plan
U=$A/v51-race58
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
N=${1:-$(mktemp -d)}
mkdir -p "$N"
J=$N/arms
M=$N/sources.json
run_panel() {
    local key=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" > "$N/$key.json"
    cmp "$N/$key.json" "$P/$key-Codex.json"
    printf 'Verified %s\n' "$key"
}
python3 -IB "$A/v51-build/audit-Codex.py" --frozen | cmp - "$A/v51-build/audit-Codex.json"
python3 -IB "$U/field-Codex.py" "$N/events.csv" | cmp - "$U/field-Codex.json"
cmp "$N/events.csv" "$U/events-Codex.csv"
run_panel sources "$P/trials-Codex.py" "$J"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$J" "$F"/agent_v{24,25,26,27,29}.py
run_panel build "$CK" build "$J" "$M"
run_panel gates "$A/v28-plan/gates-Codex.py" "$J/ab.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid"
for tag in first second;do
    mkdir "$N/$tag"
    run_panel "$tag-sources" "$P/trials-Codex.py" "$N/$tag/arms" "--$tag"
    python3 -IB "$P/stores-Codex.py" "$N/$tag" > "$N/$tag/stores.json"
    python3 -IB -c 'import json,sys; print(json.dumps({"summary":json.load(sys.stdin)["summary"]},sort_keys=True))' < "$N/$tag/stores.json" | cmp - "$P/$tag-stores-Codex.json"
done
run_panel stores "$P/stores-Codex.py" "$N"
run_panel routes "$P/routes-Codex.py" "$N" "$N/first" "$N/second"
run_panel field "$P/field-Codex.py"
for name in rotation catalog links products fragments questions boundaries rebind controls;do
    run_panel "$name" "$P/$name-Codex.py" "$N"
done
python3 -IB "$CK" matrix "$J" "$M" base,u51,room,a,b,ab 4 "$archives/fork2-v26-2026-12-17/paid" > "$N/matrix.json"
python3 -IB "$Q/transfer-Codex.py" "$J/ab.py" "$M" "$Q/extract-Codex.json" "$Q/proof-Codex.json" > "$N/transfer.json"
bash "$P/archives-Codex.sh" "$N"
run_panel regression "$P/regression-Codex.py" "$N"
run_panel audit "$P/audit-Codex.py"
if python3 -IB "$P/audit-Codex.py" --release >"$N/hold" 2>"$N/reason";then exit 1;fi
grep -Fx 'Unresolved payment and cart authority. Release blocked.' "$N/reason"
cmp "$N/hold" "$P/audit-Codex.json"
