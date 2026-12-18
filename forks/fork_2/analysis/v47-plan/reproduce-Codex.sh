#!/usr/bin/env bash
# From private/oro. Only disposable trials and offline archives.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
Q=$A/v47-plan
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
N=${1:-$(mktemp -d)}
mkdir -p "$N"
test -z "$(ls -A "$N")" || { echo 'Choose an empty directory' >&2; exit 1; }
J=$N/arms
M=$N/sources.json
printf 'Using %s for temporary sources and reports\n' "$N"
run(){
    local label=$1
    shift
    python3 -IB -X pycache_prefix="$N/cache" "$@" > "$N/$label.json" 2> "$N/$label.err"
    printf 'Completed %s\n' "$label"
}
python3 -IB "$A/v46-paid/report-Codex.py"
python3 -IB "$A/v46-paid/terminal-Codex.py"
python3 -IB "$A/v46-build/audit-Codex.py" --frozen | cmp - "$A/v46-build/audit-Codex.json"
run sources "$Q/trials-Codex.py" "$J"
cmp "$M" "$Q/sources-Codex.json"
cmp "$J/u46.py" "$F/agent_v46.py"
python3 -I -X pycache_prefix="$N/cache" -m compileall --invalidation-mode checked-hash -j 1 -q \
    "$J" "$F"/agent_v{24,25,26,27,29}.py
run links "$Q/links-Codex.py"
run extract "$Q/paid-Codex.py"
run proof "$Q/checkout-Codex.py" "$F/agent_v46.py"
run preference-all "$Q/preference-Codex.py" "$N/opening" "$J/pdc.py" "$M"
run diagnostics "$Q/diagnostics-Codex.py" "$N/extract.json" "$N/proof.json" "$N/preference-all.json"
run patterns "$Q/patterns-Codex.py" "$N/extract.json" "$N/preference-all.json"
run transfer "$Q/transfer-Codex.py" "$J/pdc.py" "$M" "$N/extract.json" "$N/proof.json"
run layout "$Q/layout-Codex.py" "$J"
for name in fresh prior;do run "$name" "$Q/stores-Codex.py" "$J" "$M" "$name";done
for name in trace recovery;do run "$name" "$Q/$name-Codex.py" "$J" "$M";done
run rechecked "$Q/history-Codex.py" "$J" "$M"
run matrix "$CK" matrix "$J" "$M" base,u46,pdc 3 "$archives/fork2-v26-2026-12-17/paid"
bash "$Q/archives-Codex.sh" "$N"
run gates "$A/v28-plan/gates-Codex.py" "$J/pdc.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid"
run build "$CK" build "$J" "$M"
run audit "$Q/audit-Codex.py"
for path in "$Q"/*-Codex.json;do
    name=$(basename "$path" -Codex.json)
    if ! cmp "$N/$name.json" "$path";then
        printf 'Inspect %s. Builder comparisons depend on the local inventory.\n' "$name" >&2
        exit 1
    fi
done
if python3 -IB "$Q/audit-Codex.py" --release > "$N/blocked.json" 2> "$N/blocked.err";then exit 1;fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/blocked.err"
cmp "$N/blocked.json" "$Q/audit-Codex.json"
echo 'Verified the development decision. Submission remains blocked.'
