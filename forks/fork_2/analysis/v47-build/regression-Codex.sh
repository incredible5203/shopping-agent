#!/usr/bin/env bash
# From private/oro. Compare the installed distribution on existing offline archives.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
Q=$A/v47-plan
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
if ! test -d "$J";then run sources "$Q/trials-Codex.py" "$J";fi
cmp "$Q/sources-Codex.json" "$M"
cmp "$F/agent_v46.py" "$J/u46.py"
cmp "$F/agent.py" "$J/pdc.py"
cmp "$F/dist/agent.py" "$F/agent.py"
cp "$F/dist/agent.py" "$J/pdc.py"
pids=()
run gates "$A/v28-plan/gates-Codex.py" "$F/dist/agent.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid" & pids+=("$!")
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q \
    "$J" "$F"/agent_v{24,25,26,27,29}.py
(
    python3 -IB "$A/v46-paid/report-Codex.py"
    python3 -IB "$A/v46-paid/terminal-Codex.py"
    python3 -IB "$A/v46-build/audit-Codex.py" --frozen | cmp - "$A/v46-build/audit-Codex.json"
    run links "$Q/links-Codex.py"
    run extract "$Q/paid-Codex.py"
    run proof "$Q/checkout-Codex.py" "$F/agent_v46.py"
    run preference-all "$Q/preference-Codex.py" "$N/opening" "$J/pdc.py" "$M"
    run diagnostics "$Q/diagnostics-Codex.py" "$N/extract.json" "$N/proof.json" "$N/preference-all.json"
    run patterns "$Q/patterns-Codex.py" "$N/extract.json" "$N/preference-all.json"
    run transfer "$Q/transfer-Codex.py" "$J/pdc.py" "$M" "$N/extract.json" "$N/proof.json"
    run layout "$Q/layout-Codex.py" "$J"
) & pids+=("$!")
(
    for name in fresh prior;do run "$name" "$Q/stores-Codex.py" "$J" "$M" "$name";done
    for name in trace recovery;do run "$name" "$Q/$name-Codex.py" "$J" "$M";done
) & pids+=("$!")
run rechecked "$Q/history-Codex.py" "$J" "$M" & pids+=("$!")
(
    run matrix "$CK" matrix "$J" "$M" base,u46,pdc 3 "$archives/fork2-v26-2026-12-17/paid"
    bash "$Q/archives-Codex.sh" "$N"
) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
run audit "$Q/audit-Codex.py"
for path in "$Q"/*-Codex.json;do
    name=$(basename "$path" -Codex.json)
    if test "$name" != build;then cmp "$N/$name.json" "$path";fi
done
cmp "$J/pdc.py" "$F/dist/agent.py"
cmp "$F/agent.py" "$F/dist/agent.py"
echo 'Verified 25 plan reports including the plan audit. The installed builder is checked separately.'
