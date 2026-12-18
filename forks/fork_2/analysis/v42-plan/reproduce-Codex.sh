#!/usr/bin/env bash
# From private/oro under CPython 3.12. All test agents live in a new temporary directory.
set -euo pipefail
F=forks/fork_2
Y=$F/analysis/v42-plan
archives=${ARCHIVES:-../../local-runs}
N=$(mktemp -d)
J=$N/arms
M=$N/sources.json
printf 'Experimental sources and reports in %s\n' "$N"
py(){ python3 -IB -X pycache_prefix="$N/cache" "$@"; }
py "$Y/sources-Codex.py" "$J" > "$M"
cmp "$M" "$Y/sources-Codex.json"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$J" "$F"/agent_v{24,25,26,27,29}.py
py "$Y/links-Codex.py" > "$N/links.json"
panels(){
    local label=$1
    shift
    py "$Y/stores-Codex.py" "$J" "$M" "$@" > "$N/$label.json" 2> "$N/$label.err"
}
job(){
    local label=$1
    shift
    py "$Y/$label-Codex.py" "$J" "$M" "$@" > "$N/$label.json" 2> "$N/$label.err"
}
pids=()
(
    bash "$Y/controls-Codex.sh" "$N"
    job union "$N/paired.json" "$archives"/fork2-v25-2026-12-17/paid
) &
pids+=("$!")
(
    panels older pressure cross adjacent
) &
pids+=("$!")
(
    panels historic stores public
    panels owners fresh additional
) &
pids+=("$!")
(
    panels turns consent followup entry
    job challenge
    job retry
    job trace
) &
pids+=("$!")
(
    job field "$N/field-tests"
    py "$Y/literal-Codex.py" "$N/field-tests" "$N/field.json" > "$N/literal.json"
    job transfer
) &
pids+=("$!")
status=0
for id in "${pids[@]}"; do wait "$id" || status=1; done
test "$status" = 0
for f in "$Y"/*-Codex.json; do
    n=${f##*/}
    if [[ $n != audit-Codex.json ]]; then cmp "$N/${n%-Codex.json}.json" "$f"; fi
done
py "$Y/audit-Codex.py" | cmp - "$Y/audit-Codex.json"
printf 'All pinned reports matched.\n'
