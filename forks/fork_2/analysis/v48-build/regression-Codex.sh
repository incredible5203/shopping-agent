#!/usr/bin/env bash
# From private/oro. Compare the installed distribution on existing offline archives.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
Q=$A/v47-plan
P=$A/v48-plan
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
N=${1:-$(mktemp -d)}
mkdir -p "$N"
J=$N/arms
M=$N/sources.json
printf 'Using %s for temporary sources and reports\n' "$N"
run(){
    local label=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" > "$N/$label.json" 2> "$N/$label.err"
    printf 'Completed %s\n' "$label"
}
if ! test -d "$J";then run sources "$P/refine-Codex.py" "$J" btvf;fi
cmp "$P/sources-Codex.json" "$M"
cmp "$F/agent_v47.py" "$J/u47.py"
cmp "$F/agent.py" "$J/btvf.py"
cmp "$F/dist/agent.py" "$F/agent.py"
cp "$F/dist/agent.py" "$J/btvf.py"
pids=()
run gates "$A/v28-plan/gates-Codex.py" "$F/dist/agent.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid" & pids+=("$!")
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q \
    "$J" "$F"/agent_v{24,25,26,27,29}.py
(
    run links "$P/links-Codex.py"
    run transfer "$Q/transfer-Codex.py" "$J/btvf.py" "$M" "$Q/extract-Codex.json" "$Q/proof-Codex.json"
    run preference "$P/preference-Codex.py" "$J" "$M"
    run audit "$P/audit-Codex.py"
) & pids+=("$!")
(
    run subsets "$P/experiments-Codex.py" "$J" "$M" store,trace,fresh,delivery,extra,product all
    run rechecked "$P/history-Codex.py" "$J" "$M"
) & pids+=("$!")
(
    run prior "$P/stores-Codex.py" "$J" "$M" prior
    run fresh "$P/stores-Codex.py" "$J" "$M" fresh
    run matrix "$CK" matrix "$J" "$M" base,u47,room,b,t,v,f,btvf 4 "$archives/fork2-v26-2026-12-17/paid"
) & pids+=("$!")
bash "$P/archives-Codex.sh" "$N" & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for name in audit endpoints fresh gates grants grid interaction links matrix past preference preserve prior rechecked reserve sources subsets transfer unseen;do
    cmp "$N/$name.json" "$P/$name-Codex.json"
done
cmp "$J/btvf.py" "$F/dist/agent.py"
cmp "$F/agent.py" "$F/dist/agent.py"
echo 'Verified 19 reports from the selected comparisons and plan audit.'
