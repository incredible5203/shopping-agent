#!/usr/bin/env bash
# From private/oro. Existing local archives only. No changes to the installed agent.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
P=$A/v48-plan
Q=$A/v47-plan
B=$A/v47-build
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
N=${1:-$(mktemp -d)}
mkdir -p "$N"
test -z "$(ls -A "$N")" || { echo 'Choose an empty directory' >&2; exit 1; }
Z=$N/final
mkdir "$Z"
J=$Z/arms
M=$Z/sources.json
printf 'Using %s for temporary sources and reports\n' "$N"
run(){
    local label=$1
    shift
    python3 -IB -X pycache_prefix="$Z/cache" "$@" > "$N/$label.json" 2> "$N/$label.err"
    printf 'Completed %s\n' "$label"
}
python3 -IB "$B/audit-Codex.py" --frozen | cmp - "$B/audit-Codex.json"
python3 -IB "$B/independent-Codex.py" "$F/agent_v47.py" | cmp - "$B/independent-Codex.json"
run links "$P/links-Codex.py"
run study "$P/sources-Codex.py" "$N/study" --study
run refine "$P/refine-Codex.py" "$N/refine" bnwf --extra
run final/sources "$P/refine-Codex.py" "$J" btvf
cmp "$M" "$P/sources-Codex.json"
cmp "$J/u47.py" "$F/agent_v47.py"
python3 -I -X pycache_prefix="$Z/cache" -m compileall --invalidation-mode checked-hash -j 1 -q \
    "$J" "$N/study" "$N/refine" "$F"/agent_v{24,25,26,27,29}.py
first=u47,room,a,n,w,f,anwf,blanket,contains,erase,opening,skip,string,combined
run pilot "$P/experiments-Codex.py" "$N/study" "$N/study.json" delivery,trace,product,store "$first"
run challenge "$P/experiments-Codex.py" "$N/study" "$N/study.json" extra,fresh "$first"
run pilot-matrix "$CK" matrix "$N/study" "$N/study.json" base,u47,room,a,n,w,f,anwf,opening,combined 5 "$archives/fork2-v26-2026-12-17/paid"
run screen "$P/experiments-Codex.py" "$N/refine" "$N/refine.json" delivery,extra,product,trace,store,fresh u47,b,n,w,f,bnwf,slow,o,plus
run screen-matrix "$CK" matrix "$N/refine" "$N/refine.json" base,u47,b,n,w,f,bnwf,o,plus 5 "$archives/fork2-v26-2026-12-17/paid"
run final/boundary "$P/boundary-Codex.py" "$N"
run final/subsets "$P/experiments-Codex.py" "$J" "$M" store,trace,fresh,delivery,extra,product,boundary all
for name in prior fresh;do run final/"$name" "$P/stores-Codex.py" "$J" "$M" "$name";done
run final/rechecked "$P/history-Codex.py" "$J" "$M"
run final/transfer "$Q/transfer-Codex.py" "$J/btvf.py" "$M" "$Q/extract-Codex.json" "$Q/proof-Codex.json"
run final/preference "$P/preference-Codex.py" "$J" "$M"
run final/matrix "$CK" matrix "$J" "$M" base,u47,room,b,t,v,f,btvf 4 "$archives/fork2-v26-2026-12-17/paid"
bash "$P/archives-Codex.sh" "$Z"
run final/gates "$A/v28-plan/gates-Codex.py" "$J/btvf.py" "$Z/gates-work" "$archives/fork2-v24-2026-12-17/paid"
run final/build "$CK" build "$J" "$M"
run final/audit "$P/audit-Codex.py"
for path in "$P"/*-Codex.json;do
    name=$(basename "$path" -Codex.json)
    file="$Z/$name.json"
    if ! test -f "$file";then file="$N/$name.json";fi
    if ! cmp "$file" "$path";then
        printf 'Inspect %s. Builder comparisons depend on the local inventory.\n' "$name" >&2
        exit 1
    fi
done
if python3 -IB "$P/audit-Codex.py" --release > "$N/blocked.json" 2> "$N/blocked.err";then exit 1;fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/blocked.err"
cmp "$N/blocked.json" "$P/audit-Codex.json"
echo 'Verified the development decision. Submission remains blocked.'
