#!/usr/bin/env bash
# From private/oro with the existing offline archives. Does not install a trial.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
U=$A/v48-build
W=$A/v49-plan
Q=$A/v47-plan
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
N=${1:-$(mktemp -d)}
mkdir -p "$N"
test -z "$(ls -A "$N")" || { echo 'Choose an empty directory' >&2; exit 1; }
J=$N/arms
M=$N/sources.json
printf 'Using %s for local trials and reports\n' "$N"
run(){
    local label=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" > "$N/$label.json" 2> "$N/$label.err"
    echo "Completed $label"
}
for testname in independent entry delay;do
    python3 -IB "$U/$testname-Codex.py" "$F/agent_v48.py" | cmp - "$U/$testname-Codex.json"
done
run study "$W/trials-Codex.py" "$N/study" dnfo --study
run expanded "$W/trials-Codex.py" "$N/expanded" cyo
run sources "$W/trials-Codex.py" "$J" cyp
cmp "$M" "$W/sources-Codex.json"
run links "$W/trace-Codex.py" "$J" "$M" --map
run pilot "$W/compare-Codex.py" "$N/study" "$N/study.json" new,entry,additional,opening,delay u48,room,d,n,f,o,dnfo,skip,erase,blanket,late,wide,mirror,reset
run pilot-matrix "$CK" matrix "$N/study" "$N/study.json" base,u48,room,d,n,f,o,dnfo,mirror,reset 5 "$archives/fork2-v26-2026-12-17/paid"
run expanded-prior "$W/history-Codex.py" "$N/expanded" "$N/expanded.json" prior
run expanded-matrix "$CK" matrix "$N/expanded" "$N/expanded.json" base,u48,room,c,y,o,cyo 4 "$archives/fork2-v26-2026-12-17/paid"
run dispatch "$W/compare-Codex.py" "$J" "$M" independent,new,delay,entry,additional,opening all
run challenge "$W/challenge-Codex.py" "$N"
run trace "$W/trace-Codex.py" "$J" "$M"
run amounts "$W/amounts-Codex.py" "$N"
run limits "$W/limits-Codex.py" "$N"
run previous "$W/compare-Codex.py" "$J" "$M" store,trace,fresh,delivery,extra,product,boundary all
for panel in prior fresh rechecked preference;do
    run "$panel" "$W/history-Codex.py" "$J" "$M" "$panel"
done
run transfer "$Q/transfer-Codex.py" "$J/cyp.py" "$M" "$Q/extract-Codex.json" "$Q/proof-Codex.json"
run separate "$W/separate-Codex.py" "$N"
run matrix "$CK" matrix "$J" "$M" base,u48,room,c,y,p,cyp 4 "$archives/fork2-v26-2026-12-17/paid"
bash "$W/archives-Codex.sh" "$N"
run editing "$W/editing-Codex.py" "$N"
run gates "$A/v28-plan/gates-Codex.py" "$J/cyp.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid"
run build "$CK" build "$J" "$M"
run audit "$W/audit-Codex.py"
for path in "$W"/*-Codex.json;do
    name=$(basename "$path" -Codex.json)
    cmp "$path" "$N/$name.json" || { echo "Check $name. Builder and team inventories may have changed." >&2;exit 1; }
done
if python3 -IB "$W/audit-Codex.py" --release > "$N/refusal.json" 2>"$N/refusal.err";then exit 1;fi
grep -Fx 'Unsafe residual paths. Do not recommend further submission.' "$N/refusal.err"
cmp "$N/refusal.json" "$W/audit-Codex.json"
echo 'Verified the development comparison and the independent release hold.'
