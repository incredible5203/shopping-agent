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
W=$(mktemp -d)
printf 'Temporary trials and reports in %s\n' "$W"
C=$W/arms
I=$W/sources.json
py(){ python3 -IB -X pycache_prefix="$W/cache" "$@"; }
py "$Z/audit.py" > "$W/paid-audit"
py "$P/sources-Codex.py" "$C" > "$I"
cp "$F/agent_v39.py" "$W/u39.py"
python3 -I -X pycache_prefix="$W/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$C" "$F"/agent_v{24,25,26,27,29}.py
py "$P/ledger-Codex.py" > "$W/ledger.json"
py "$P/signals-Codex.py" > "$W/signals.json"
py "$P/boundaries-Codex.py" "$C" "$I" "$W/signals.json" > "$W/boundaries.json"
for n in consent followup entry; do
    py "$P/$n-Codex.py" "$C" "$I" > "$W/$n.json"
done
py "$P/stores-Codex.py" "$C" "$I" additional > "$W/additional.json"
py "$P/stores-Codex.py" "$C" "$I" adjacent stores fresh public pressure cross > "$W/previous.json"
py "$OLD/sequence-Codex.py" "$W/u39.py" "$C"/{u40,rwdpc,rwdpca}.py > "$W/grants.json"
py "$OLD/unseen-Codex.py" "$W/u39.py" "$C"/{u40,rwdpc,rwdpca}.py > "$W/unseen.json"
py "$CK" matrix "$C" "$I" base,u40,rwdpc 3 "$archives"/fork2-v26-2026-12-17/paid > "$W/matrix.json"
py "$A/v29-plan/endpoints-Codex.py" "$C" "$I" base,u40,rwdpc > "$W/endpoints.json"
py "$A/v29-plan/reserve-check-Codex.py" "$C" "$I" base,u40,rwdpc > "$W/reserve.json"
py "$A/v36-plan/entry-challenge-Codex.py" "$C/base.py" "$C/rwdpc.py" > "$W/extra.json"
py "$A/v36-plan/interaction-Codex.py" "$C" "$I" > "$W/interaction.json"
py "$CK" replay "$C" "$I" u40,rwdpc 3 "$archives"/fork2-v29-2026-12-17/paid > "$W/grid.json"
py "$CK" replay "$C" "$I" rwdpc 3 "$archives"/fork2-v{27,26,25,24}-2026-12-17/paid > "$W/past.json"
py "$CK" preserve "$C" "$I" > "$W/preserve.json"
py "$A/v36-plan/entry-panel-Codex.py" "$C/base.py" "$C/rwdpc.py" > "$W/public-entry.json"
py "$CK" paired "$C" "$I" "$W/paired-data" "$archives"/fork2-v25-2026-12-17/paid > "$W/paired.json"
py "$P/union-Codex.py" "$C" "$I" "$W/paired.json" "$archives"/fork2-v25-2026-12-17/paid > "$W/union.json"
py "$CK" build "$C" "$I" > "$W/build.json"
for f in "$P"/*-Codex.json; do
    n=${f##*/}
    cmp "$W/${n%-Codex.json}.json" "$f"
done
py "$P/audit-Codex.py"
