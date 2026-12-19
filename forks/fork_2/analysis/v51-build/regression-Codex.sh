#!/usr/bin/env bash
# Run in private/oro on the installed v51 checkout. No network or provider calls.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
T=$A/v51-plan
U=$A/v51-race58
Q=$A/v47-plan
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
N=${1:-$(mktemp -d)}
mkdir -p "$N"
J=$N/arms
M=$N/sources.json
run(){
    local label=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" > "$N/$label.json" 2> "$N/$label.err" || {
        tail -20 "$N/$label.err" >&2
        return 1
    }
    printf 'Completed %s\n' "$label"
}
if ! test -d "$J";then run sources "$T/trials-Codex.py" "$J";fi
cmp "$M" "$T/sources-Codex.json"
cmp "$F/agent_v50.py" "$J/u50.py"
cmp "$F/agent.py" "$J/ab.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$J/ab.py"
mkdir "$N/first" "$N/race"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$J" "$F"/agent_v{24,25,26,27,29}.py
pids=()
bash "$T/archives-Codex.sh" "$N" & pids+=("$!")
(
    run matrix "$CK" matrix "$J" "$M" base,u50,room,a,b,ab 4 "$archives/fork2-v26-2026-12-17/paid"
    for panel in prior fresh preference rechecked;do
        run "$panel" "$T/history-Codex.py" "$J" "$M" "$panel"
    done
) & pids+=("$!")
(
    for panel in focused dispatch previous contrast;do
        run "$panel" "$T/compare-Codex.py" "$N" "$panel"
    done
) & pids+=("$!")
(
    run clauses "$T/clauses-Codex.py" "$N"
    for panel in duty contact frozen entry replies;do
        run "$panel" "$T/compare-Codex.py" "$N" "$panel"
    done
    for panel in limits answers adverse revisions;do run "$panel" "$T/$panel-Codex.py" "$N";done
    run first-sources "$T/trials-Codex.py" "$N/first/arms" --first
    cp "$N/first-sources.json" "$N/first/sources.json"
    run first-answers "$T/answers-Codex.py" "$N/first"
) & pids+=("$!")
(
    run observed "$T/observe-Codex.py" "$F/agent_v50.py"
    run trial "$T/observe-Codex.py" "$F/dist/agent.py"
    run price "$T/observe-Codex.py" "$J/a.py"
    run links "$T/paths-Codex.py" "$N" --map
    run trace "$T/paths-Codex.py" "$N"
    run separate "$T/separate-Codex.py" "$N"
    run transfer "$Q/transfer-Codex.py" "$J/ab.py" "$M" "$Q/extract-Codex.json" "$Q/proof-Codex.json"
    run audit "$T/audit-Codex.py"
) & pids+=("$!")
(
    run gates "$A/v28-plan/gates-Codex.py" "$F/dist/agent.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid"
    run race/field "$U/field-Codex.py" "$N/race/events.csv"
    cmp "$N/race/events.csv" "$U/events-Codex.csv"
    for name in receipts shops questions scope;do run "race/$name" "$U/$name-Codex.py" "$N";done
    run race/check "$U/check-Codex.py"
) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for path in "$T"/*-Codex.json;do
    name=$(basename "$path" -Codex.json)
    if [[ "$name" != build ]];then cmp "$N/$name.json" "$path";fi
done
for path in "$U"/*-Codex.json;do
    name=$(basename "$path" -Codex.json)
    cmp "$N/race/$name.json" "$path"
done
cmp "$J/ab.py" "$F/dist/agent.py"
cmp "$J/ab.py" "$F/agent.py"
echo 'Verified 39 plan reports, six Race 58 reports and the event ledger.'
