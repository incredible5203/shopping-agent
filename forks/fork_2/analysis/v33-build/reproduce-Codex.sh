#!/usr/bin/env bash
# Run from the private/oro Git root at the v33 development snapshot.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
P=$A/v29-plan
Q=$A/v29-review
G=$A/v28-plan
L=$A/v33-plan
T=$A/v33-build
K=$(mktemp -d)
printf 'Temporary directory %s\n' "$K"
Z=$K/arms
E=$K/extended
R=$K/revised
I=$K/revised.json
N=../../local-runs/fork2-v29-2026-12-17/paid
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D27=../../local-runs/fork2-v27-2026-12-17/paid

python3 -IB "$L/audit-Codex.py" | cmp - "$L/audit-Codex.json"
python3 -IB "$L/revision-Codex.py" "$R" > "$I"
cmp "$I" "$L/revised-Codex.json"
cmp "$R/base.py" "$F/agent_v32.py"
cmp "$R/reop.py" "$F/agent.py"
cmp "$R/reop.py" "$F/dist/agent.py"
python3 -IB forks/fork_1/build_fork.py --line fork_2 > "$K/build-output.json"
cmp "$K/build-output.json" "$T/build-Codex.json"
cmp "$R/reop.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$R/reop.py"
python3 -IB "$L/sources-Codex.py" "$Z" > "$K/pins.json"
python3 -IB "$L/sources-Codex.py" "$E" --extended > "$K/extended.json"
cmp "$K/pins.json" "$L/sources-Codex.json"
cmp "$K/extended.json" "$L/extended-Codex.json"

python3 -IB "$T/entry-Codex.py" "$R" | cmp - "$T/entry-Codex.json"
python3 -IB "$T/basket-Codex.py" | cmp - "$T/basket-Codex.json"
python3 -IB "$T/stock-Codex.py" | cmp - "$T/stock-Codex.json"
python3 -IB "$T/choice-Codex.py" | cmp - "$T/choice-Codex.json"
python3 -IB "$T/choice-Codex.py" --clarify | cmp - "$T/choice-clarified-Codex.json"

python3 -IB "$L/structure-Codex.py" "$R" > "$K/structure.json"
python3 -IB "$L/request-Codex.py" "$R" > "$K/request.json"
python3 -IB "$L/cross-Codex.py" "$R" > "$K/cross.json"
python3 -IB "$L/cross-trace-Codex.py" "$R" > "$K/cross-trace.json"
python3 -IB "$L/route-Codex.py" "$R" > "$K/route.json"
python3 -IB "$L/budget-Codex.py" "$R" > "$K/budget.json"
python3 -IB "$L/preserve-Codex.py" "$R" > "$K/preserve.json"

python3 -IB "$L/cart-check-Codex.py" "$Z/o.py" "$Z/co.py" > "$K/cart-check.json"
python3 -IB "$L/cart-stores-Codex.py" "$Z/o.py" "$Z/co.py" > "$K/cart-stores.json"
python3 -IB "$L/cart-regrant-Codex.py" "$Z/o.py" "$Z/co.py" > "$K/cart-regrant.json"
python3 -IB "$L/cart-followup-Codex.py" "$R" > "$K/cart-followup.json"

python3 -IB "$L/choice-replay-Codex.py" > "$K/choice-replay.json"
python3 -IB "$L/choice-store-Codex.py" > "$K/choice-store.json"
python3 -IB "$L/choice-preference-Codex.py" > "$K/choice-preference.json"
python3 -IB "$L/choice-preference-Codex.py" --revised > "$K/choice-revised.json"
python3 -IB "$L/choice-revision-Codex.py" > "$K/choice-revision.json"
python3 -IB "$L/choice-entry-Codex.py" > "$K/choice-entry.json"

python3 -IB "$L/basket-stores-Codex.py" > "$K/basket-stores.json"
python3 -IB "$L/basket-fields-Codex.py" > "$K/basket-fields.json"
python3 -IB "$L/basket-history-Codex.py" "$N" > "$K/basket-history.json"
python3 -IB "$L/basket-evidence-Codex.py" "$N" > "$K/basket-evidence.json"
python3 -IB "$L/basket-check-Codex.py" > "$K/basket-check.json"

python3 -IB "$L/matrix-Codex.py" "$R" "$D26" "$I" > "$K/matrix-final.json"
python3 -IB "$Q/compare-Codex.py" "$R" "$I" > "$K/compare-final.json"
python3 -IB "$P/endpoints-Codex.py" "$R" "$I" base,r,e,o,p,re,ro,rp,op,reo,rep,rop,reop > "$K/endpoints-final.json"
python3 -IB "$P/reserve-check-Codex.py" "$R" "$I" base,r,e,o,p,re,ro,rp,op,reo,rep,rop,reop > "$K/reserve-final.json"
python3 -IB "$L/replay-Codex.py" "$R" "$I" r,e,o,p,re,ro,rp,op,reo,rep,rop,reop 5 "$N" > "$K/grid-final.json"
python3 -IB "$L/replay-Codex.py" "$R" "$I" reop 6 "$D27" "$D26" "$D25" "$D24" > "$K/past-final.json"
python3 -IB "$L/paired-Codex.py" "$R/reop.py" "$K/paired-final-rerun" "$D25" "$I" > "$K/paired-final.json"
python3 -IB "$G/gates-Codex.py" "$R/reop.py" "$K/gates-final-work" "$D24" > "$K/gates-final.json"

python3 -IB "$T/audit-Codex.py" "$K" | cmp - "$T/audit-Codex.json"
