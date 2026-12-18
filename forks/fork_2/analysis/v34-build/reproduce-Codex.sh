#!/usr/bin/env bash
# Run at the v34 build snapshot from the private/oro Git root with the archived fixtures.
set -euo pipefail
F=forks/fork_2
A=$F/analysis
W=$A/v34-plan
T=$A/v34-build
G=$A/v28-plan
P=$A/v29-plan
Q=$A/v29-review
archives=${ARCHIVES:-../../local-runs}
D24=$archives/fork2-v24-2026-12-17/paid
D25=$archives/fork2-v25-2026-12-17/paid
D26=$archives/fork2-v26-2026-12-17/paid
D27=$archives/fork2-v27-2026-12-17/paid
N=$archives/fork2-v29-2026-12-17/paid
K=$(mktemp -d)
printf 'Temporary directory %s\n' "$K"
R=$K/arms
J34=$K/revision
I=$K/sources.json
C34=$R/dcis.py
ALL34=base,room,d,c,i,s,dc,di,ds,ci,cs,is,dci,dcs,dis,cis,dcis

python3 -IB "$W/audit-Codex.py" | cmp - "$W/audit-Codex.json"
python3 -IB "$W/sources-Codex.py" "$R" > "$I"
cmp "$I" "$W/sources-Codex.json"
cmp "$R/base.py" "$F/agent_v33.py"
cmp "$C34" "$F/agent.py"
cmp "$F/agent.py" "$F/dist/agent.py"
cp "$F/dist/agent.py" "$C34"
python3 -IB "$W/revision-Codex.py" "$J34" | cmp - "$W/revision-Codex.json"
python3 -IB "$W/stock-arms-Codex.py" "$K/local" | cmp - "$W/stock-arms-Codex.json"
python3 -I -X pycache_prefix="$K/cache" -m compileall --invalidation-mode checked-hash -j 1 -q "$R" "$F"/agent_v{24,25,26,27,29}.py
python3 -IB "$T/entry-Codex.py" "$F/dist/agent.py" | cmp - "$T/entry-Codex.json"
python3 -IB "$T/stock-Codex.py" "$F/dist/agent.py" --installed | cmp - "$T/stock-Codex.json"
python3 -IB "$T/choice-Codex.py" "$F/dist/agent.py" --installed | cmp - "$T/choice-Codex.json"
python3 -IB "$G/gates-Codex.py" "$C34" "$K/gates-work" "$D24" > "$K/gates.json"
python3 -IB "$W/matrix-Codex.py" "$R" "$D26" "$I" 5 > "$K/matrix.json"
python3 -IB -X pycache_prefix="$K/cache" "$W/checks-Codex.py" replay "$R" "$I" "${ALL34#base,}" 5 "$N" > "$K/grid.json"
python3 -IB "$W/seller-revision-Codex.py" "$J34"/{base,room,event,relay,scoped,both}.py "$R"/{d,dcis}.py > "$K/seller-revision.json"
python3 -IB "$W/intake-Codex.py" "$C34" > "$K/intake-final.json"
python3 -IB -X pycache_prefix="$K/cache" "$W/checks-Codex.py" replay "$R" "$I" dcis 4 "$D27" "$D26" "$D25" "$D24" > "$K/past.json"
python3 -IB "$W/checks-Codex.py" paired "$R" "$I" "$K/paired-work" "$D25" > "$K/paired.json"
python3 -IB "$Q/compare-Codex.py" "$R" "$I" > "$K/compare.json"
python3 -IB "$P/endpoints-Codex.py" "$R" "$I" "$ALL34" > "$K/endpoints.json"
python3 -IB "$P/reserve-check-Codex.py" "$R" "$I" "$ALL34" > "$K/reserve.json"
python3 -IB "$W/structure-Codex.py" "$R" "$I" > "$K/structure.json"
python3 -IB "$W/preserve-Codex.py" "$R" "$I" > "$K/preserve.json"
python3 -IB -X pycache_prefix="$K/cache" "$W/history-Codex.py" "$R" "$I" "$N" > "$K/history.json"
python3 -IB "$W/joint-Codex.py" "$R" "$I" > "$K/joint.json"
python3 -IB "$W/handoff-Codex.py" "$C34" > "$K/handoff.json"
python3 -IB "$W/choice-store-Codex.py" "$C34" > "$K/choice-final.json"
python3 -IB "$W/choice-trace-Codex.py" "$C34" > "$K/choice-trace-final.json"
python3 -IB "$W/stock-Codex.py" "$C34" > "$K/stock-final.json"
python3 -IB "$W/stock-language-Codex.py" "$C34" > "$K/stock-language-final.json"
python3 -IB "$W/stock-binding-Codex.py" "$C34" > "$K/stock-binding-final.json"
python3 -IB "$W/stock-budget-Codex.py" "$K"/local/{g,e,ge,j,jg,je,jge}.py "$C34" > "$K/stock-budget.json"
python3 -IB "$W/stock-phrases-Codex.py" "$C34" > "$K/stock-phrases.json"
python3 -IB "$W/intake-window-Codex.py" "$C34" > "$K/intake-window.json"
python3 -IB "$T/audit-Codex.py" "$K" | cmp - "$T/audit-Codex.json"
