#!/usr/bin/env bash
# From private/oro with the v52 distribution and existing local archives.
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
run(){
    local label=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" > "$N/$label.json" 2> "$N/$label.err" || {
        tail -20 "$N/$label.err" >&2
        return 1
    }
    printf 'Completed %s\n' "$label"
}
if ! test -d "$J";then run sources "$P/trials-Codex.py" "$J";fi
cmp "$M" "$P/sources-Codex.json"
cmp "$F/agent_v51.py" "$J/u51.py"
cmp "$F/agent.py" "$J/ab.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$J/ab.py"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$J" "$F"/agent_v{24,25,26,27,29}.py
pids=()
bash "$P/archives-Codex.sh" "$N" & pids+=("$!")
(
    run matrix "$CK" matrix "$J" "$M" base,u51,room,a,b,ab 4 "$archives/fork2-v26-2026-12-17/paid"
    run transfer "$Q/transfer-Codex.py" "$J/ab.py" "$M" "$Q/extract-Codex.json" "$Q/proof-Codex.json"
) & pids+=("$!")
(
    run controls "$P/controls-Codex.py" "$N"
) & pids+=("$!")
(
    for tag in first second;do
        mkdir "$N/$tag"
        run "$tag-sources" "$P/trials-Codex.py" "$N/$tag/arms" "--$tag"
        run "$tag/stores" "$P/stores-Codex.py" "$N/$tag"
        python3 -IB -c 'import json,sys; print(json.dumps({"summary":json.load(sys.stdin)["summary"]},sort_keys=True))' < "$N/$tag/stores.json" > "$N/$tag-stores.json"
    done
    run routes "$P/routes-Codex.py" "$N" "$N/first" "$N/second"
) & pids+=("$!")
(
    run stores "$P/stores-Codex.py" "$N"
    for panel in catalog links products fragments questions boundaries rebind;do run "$panel" "$P/$panel-Codex.py" "$N";done
    run rotation "$P/rotation-Codex.py" "$N"
) & pids+=("$!")
(
    run gates "$A/v28-plan/gates-Codex.py" "$F/dist/agent.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid"
    run chronology "$U/field-Codex.py" "$N/events.csv"
    cmp "$N/chronology.json" "$U/field-Codex.json"
    cmp "$N/events.csv" "$U/events-Codex.csv"
    run field "$P/field-Codex.py"
    run audit "$P/audit-Codex.py"
) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
run regression "$P/regression-Codex.py" "$N"
for path in "$P"/*-Codex.json;do
    name=$(basename "$path" -Codex.json)
    if [[ "$name" != build ]];then cmp "$N/$name.json" "$path";fi
done
cmp "$J/ab.py" "$F/dist/agent.py"
cmp "$J/ab.py" "$F/agent.py"
echo 'Verified 20 plan reports and Race 58 chronology.'
