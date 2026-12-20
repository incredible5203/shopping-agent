#!/usr/bin/env bash
# Compare every selected store result and the two adverse programs using the pinned sources.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v79-plan
q=$1
tasks=()
bash "$P/selected-Codex.sh" "$q" nrac >"$q/selected.log" 2>&1 & tasks+=("$!")
python3 -IB "$P/screen-Codex.py" "$q" v78 > "$q/control.log"
for group in 'layout nrac' 'sticky anyterm' 'nr ac';do
    python3 -IB "$P/screen-Codex.py" "$q" $group >"$q/${group%% *}.log" & tasks+=("$!")
done
for panel in awards continuity; do
    python3 -IB "$P/$panel-Codex.py" "$q" v78 nrac nr ac sticky anyterm >"$q/$panel.log" & tasks+=("$!")
done
python3 -IB "$P/timing-Codex.py" "$q" >"$q/timing.json"
status=0
for id in "${tasks[@]}";do wait "$id"||status=1;done
exit "$status"
