#!/usr/bin/env bash
# Run from private/oro. Only disposable experiments, local fixture stores and archived requests.
set -euo pipefail
F=forks/fork_2
Z=$F/analysis/v44-plan
N=${1:-$(mktemp -d)}
J=$N/arms
M=$N/sources.json
mkdir -p "$N"
archives=${ARCHIVES:-../../local-runs}
printf 'Reports and temporary variants in %s\n' "$N"
py(){ python3 -IB -X pycache_prefix="$N/cache" "$@"; }
if ! test -d "$J";then py "$Z/sources-Codex.py" "$J" > "$M";fi
cmp "$M" "$Z/sources-Codex.json"
cmp "$F/agent_v43.py" "$J/u43.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cmp "$F/dist/agent.py" "$J/ncq.py"
cp "$F/dist/agent.py" "$J/ncq.py"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$J" "$F"/agent_v{24,25,26,27,29}.py
py "$Z/links-Codex.py" > "$N/links.json"
one(){
    local name=$1
    shift
    py "$Z/$name-Codex.py" "$J" "$M" "$@" > "$N/$name.json" 2> "$N/$name.err"
}
panels(){
    local name=$1
    shift
    py "$Z/panels-Codex.py" "$J" "$M" "$@" > "$N/$name.json" 2> "$N/$name.err"
}
pids=()
py "$F/analysis/v28-plan/gates-Codex.py" "$F/dist/agent.py" "$N/gates-work" "$archives"/fork2-v24-2026-12-17/paid > "$N/gates.json" 2> "$N/gates.err" & pids+=("$!")
bash "$Z/controls-Codex.sh" "$N" > "$N/controls.log" & pids+=("$!")
panels history stores public & pids+=("$!")
panels limits cross pressure adjacent & pids+=("$!")
panels dialogue challenge entry trace consent followup & pids+=("$!")
panels owners additional fresh & pids+=("$!")
(
    one strict "$F/analysis/v43-plan/fresh-Codex.json"
    one boundaries
    one contacts
    one continuity
) & pids+=("$!")
(
    one notices
    one alternatives
    one optional
    one exceptions
    one transfer
) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for f in "$Z"/*-Codex.json;do
    name=${f##*/}
    if [[ $name != audit-Codex.json && $name != build-Codex.json ]];then cmp "$N/${name%-Codex.json}.json" "$f";fi
done
py "$Z/audit-Codex.py" | cmp - "$Z/audit-Codex.json"
if py "$Z/audit-Codex.py" --release > "$N/blocked.json" 2> "$N/blocked.err";then exit 1;fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/blocked.err"
cmp "$J/ncq.py" "$F/dist/agent.py"
echo 'Verified 28 reports. Compare the development, scratch and independent reports separately.'
