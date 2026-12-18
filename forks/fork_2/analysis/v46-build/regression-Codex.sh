#!/usr/bin/env bash
# Run from private/oro with local archive access. Use an empty directory.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
E=$A/v46-plan
N=${1:-$(mktemp -d)}
mkdir -p "$N"
T=$N/study
B=$N/broad
J=$N/arms
M=$N/sources.json
mkdir "$T" "$B"
printf 'Disposable sources and results in %s\n' "$N"
py(){ python3 -IB -X pycache_prefix="$N/cache" "$@"; }
run(){
    local label=$1
    shift
    py "$@" > "$N/$label.json" 2> "$N/$label.err"
    printf 'Completed %s\n' "$label"
}
if ! test -d "$J";then run sources "$E/finalists-Codex.py" "$J";fi
cmp "$J/jkh.py" "$F/agent.py"
cmp "$F/dist/agent.py" "$F/agent.py"
cp "$F/dist/agent.py" "$J/jkh.py"
run broad "$E/finalists-Codex.py" "$B/arms" --broad
py "$E/sources-Codex.py" "$T/arms" > "$T/sources.json"
cmp "$M" "$E/finalists-Codex.json"
cmp "$T/sources.json" "$E/sources-Codex.json"
cmp "$N/broad.json" "$E/broad-Codex.json"
cmp "$J/u45.py" "$F/agent_v45.py"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q \
    "$J" "$T/arms" "$B/arms" "$F"/agent_v{24,25,26,27,29}.py
run links "$E/links-Codex.py"
archives=${ARCHIVES:-../../local-runs}
pids=()
bash "$E/qualify-Codex.sh" "$N" > "$N/control.log" & pids+=("$!")
run gates "$A/v28-plan/gates-Codex.py" "$F/dist/agent.py" "$N/gates-work" "$archives"/fork2-v24-2026-12-17/paid & pids+=("$!")
(
run broad-matrix "$A/v36-plan/checks-Codex.py" matrix "$B/arms" "$N/broad.json" base,u45,jkh 3 \
    "$archives"/fork2-v26-2026-12-17/paid
run counter "$E/counterexamples-Codex.py" "$T/arms" "$T/sources.json" u45 x a y c ac z b bc
for name in dialogue independent contacts;do
    run "$name" "$E/dialogue-Codex.py" "$T/arms" "$T/sources.json" "$name"
done
run residual "$E/residual-Codex.py" "$T/arms/bc.py" "$N/follow-ups"
for name in scope wording;do
    run "$name" "$E/$name-Codex.py" "$T/arms" "$N/follow-ups" "$N/residual.json"
done
) & pids+=("$!")
(
run cart "$E/cart-Codex.py" "$T/arms" "$N/cart-check"
run product "$E/product-Codex.py" "$T/arms" "$N/preferences"
) & pids+=("$!")
(
run complete "$E/complete-Codex.py" "$J" "$M"
run history "$E/history-Codex.py" "$J" "$B/arms"
for name in opening transfer;do run "$name" "$E/$name-Codex.py" "$J";done
run continuity "$E/continuity-Codex.py" "$J/jkh.py"
) & pids+=("$!")
for names in "earlier stores public" "limits cross pressure adjacent" "owners fresh additional" "turns challenge entry trace consent followup";do
    read -ra spec <<<"$names"
    run "${spec[0]}" "$E/panels-Codex.py" "$J" "$M" "${spec[@]:1}" & pids+=("$!")
done
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for report in "$E"/*-Codex.json;do
    filename=${report##*/}
    case "$filename" in
        audit-Codex.json|build-Codex.json|finalists-Codex.json|sources-Codex.json) continue ;;
    esac
    cmp "$N/${filename%-Codex.json}.json" "$report"
done
py "$E/audit-Codex.py" | cmp - "$E/audit-Codex.json"
cmp "$J/jkh.py" "$F/dist/agent.py"
echo 'Verified all 32 plan inputs and reports excluding the audit and builder. Check the current inventory separately.'
