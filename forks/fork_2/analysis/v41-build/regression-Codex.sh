#!/usr/bin/env bash
# From private/oro, with Python 3.12 and the original local archives.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
P=$A/v41-plan
OLD=$A/v40-plan
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
Z=notes/race52-57-simulation-Codex
W=${1:-$(mktemp -d)}
printf 'Temporary trials and reports in %s\n' "$W"
C=$W/arms
I=$W/sources.json
py(){ python3 -IB -X pycache_prefix="$W/cache" "$@"; }
if ! test -d "$C"; then
    py "$P/sources-Codex.py" "$C" > "$I"
fi
cmp "$I" "$P/sources-Codex.json"
cmp "$F/agent_v40.py" "$C/u40.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cmp "$F/dist/agent.py" "$C/rwdpc.py"
cp "$F/dist/agent.py" "$C/rwdpc.py"
cp "$F/agent_v39.py" "$W/u39.py"
python3 -I -X pycache_prefix="$W/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$C" "$F"/agent_v{24,25,26,27,29}.py
check(){
    local n=$1
    shift
    py "$@" > "$W/$n.json" 2> "$W/$n.err"
    cmp "$W/$n.json" "$P/$n-Codex.json"
    printf 'Matched %s\n' "$n"
}
pids=()
(
    check additional "$P/stores-Codex.py" "$C" "$I" additional
) &
pids+=("$!")
(
    check previous "$P/stores-Codex.py" "$C" "$I" adjacent stores fresh public pressure cross
) &
pids+=("$!")
(
    check grid "$CK" replay "$C" "$I" u40,rwdpc 2 "$archives"/fork2-v29-2026-12-17/paid
    check past "$CK" replay "$C" "$I" rwdpc 2 "$archives"/fork2-v{27,26,25,24}-2026-12-17/paid
    check matrix "$CK" matrix "$C" "$I" base,u40,rwdpc 2 "$archives"/fork2-v26-2026-12-17/paid
    check reserve "$A/v29-plan/reserve-check-Codex.py" "$C" "$I" base,u40,rwdpc
) &
pids+=("$!")
(
    check paired "$CK" paired "$C" "$I" "$W/paired-data" "$archives"/fork2-v25-2026-12-17/paid
    check union "$P/union-Codex.py" "$C" "$I" "$W/paired.json" "$archives"/fork2-v25-2026-12-17/paid
    check preserve "$CK" preserve "$C" "$I"
    check endpoints "$A/v29-plan/endpoints-Codex.py" "$C" "$I" base,u40,rwdpc
) &
pids+=("$!")
(
    check grants "$OLD/sequence-Codex.py" "$W/u39.py" "$C"/{u40,rwdpc,rwdpca}.py
    check unseen "$OLD/unseen-Codex.py" "$W/u39.py" "$C"/{u40,rwdpc,rwdpca}.py
    check consent "$P/consent-Codex.py" "$C" "$I"
    check entry "$P/entry-Codex.py" "$C" "$I"
    check followup "$P/followup-Codex.py" "$C" "$I"
    check interaction "$A/v36-plan/interaction-Codex.py" "$C" "$I"
    check public-entry "$A/v36-plan/entry-panel-Codex.py" "$C/base.py" "$C/rwdpc.py"
    check extra "$A/v36-plan/entry-challenge-Codex.py" "$C/base.py" "$C/rwdpc.py"
) &
pids+=("$!")
(
    py "$Z/audit.py" > "$W/paid-audit"
    check ledger "$P/ledger-Codex.py"
    check signals "$P/signals-Codex.py"
    check boundaries "$P/boundaries-Codex.py" "$C" "$I" "$W/signals.json"
    py "$A/v28-plan/gates-Codex.py" "$F/dist/agent.py" "$W/independent-gates" "$archives"/fork2-v24-2026-12-17/paid > "$W/gates.json" 2> "$W/gates.err"
) &
pids+=("$!")
status=0
for id in "${pids[@]}"; do wait "$id" || status=1; done
test "$status" = 0
for f in "$P"/*-Codex.json; do
    n=${f##*/}
    if [[ $n != build-Codex.json ]]; then cmp "$W/${n%-Codex.json}.json" "$f"; fi
done
py "$P/audit-Codex.py" > "$W/plan-audit.json"
printf 'Planning evidence matched. Review the current builder and independent gates separately.\n'
