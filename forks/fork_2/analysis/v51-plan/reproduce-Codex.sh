#!/usr/bin/env bash
# Run from private/oro. Only disposable agents and existing recordings are used.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
T=$A/v51-plan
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
mkdir "$N/first"
run first-sources "$T/trials-Codex.py" "$N/first/arms" --first
cp "$N/first-sources.json" "$N/first/sources.json"
run first-answers "$T/answers-Codex.py" "$N/first"
run sources "$T/trials-Codex.py" "$J"
run clauses "$T/clauses-Codex.py" "$N"
for panel in duty contact frozen focused dispatch previous entry replies contrast;do
    run "$panel" "$T/compare-Codex.py" "$N" "$panel"
done
for panel in limits answers adverse;do
    run "$panel" "$T/$panel-Codex.py" "$N"
done
run revisions "$T/revisions-Codex.py" "$N"
run observed "$T/observe-Codex.py" "$F/agent_v50.py"
run trial "$T/observe-Codex.py" "$J/ab.py"
run price "$T/observe-Codex.py" "$J/a.py"
run links "$T/paths-Codex.py" "$N" --map
run trace "$T/paths-Codex.py" "$N"
for panel in prior fresh preference rechecked;do
    run "$panel" "$T/history-Codex.py" "$J" "$M" "$panel"
done
run separate "$T/separate-Codex.py" "$N"
run matrix "$CK" matrix "$J" "$M" base,u50,room,a,b,ab 4 "$archives/fork2-v26-2026-12-17/paid"
run transfer "$Q/transfer-Codex.py" "$J/ab.py" "$M" "$Q/extract-Codex.json" "$Q/proof-Codex.json"
bash "$T/archives-Codex.sh" "$N"
run build "$CK" build "$J" "$M"
run gates "$A/v28-plan/gates-Codex.py" "$J/ab.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid"
for path in "$T"/*-Codex.json;do
    name=$(basename "$path" -Codex.json)
    if [[ "$name" != audit ]];then cmp "$N/$name.json" "$path";fi
done
run audit "$T/audit-Codex.py"
cmp "$N/audit.json" "$T/audit-Codex.json"
if python3 -IB "$T/audit-Codex.py" --release >"$N/blocked.json" 2>"$N/blocked.err";then exit 1;fi
grep -Fx 'Residual authorization failures. Do not recommend submission.' "$N/blocked.err"
cmp "$N/blocked.json" "$N/audit.json"
echo 'Verified the local comparisons, development decision and release hold.'
