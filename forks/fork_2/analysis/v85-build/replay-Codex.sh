#!/usr/bin/env bash
# From private/oro. Run in an empty scratch directory with the team's archived inputs.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v85-plan
D=$A/v85-reassessment
B=$A/v85-build
q=$1
mkdir -p "$q"
q=$(realpath "$q")
python3 -IB "$B/implement-Codex.py"
python3 -IB "$P/trials-Codex.py" "$q" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$q"
python3 -IB "$D/trials-Codex.py" "$q"
cmp "$q/arms/pricedrop.py" "$A/../agent.py"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$q/review"
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py > "$q/current-store.log" 2>&1)
cp "$q/current-store.log" "$q/store.log"
bash "$D/focused-Codex.sh" "$q"
for name in cross adverse cancellation;do python3 -IB "$D/$name-Codex.py" "$q";done
python3 -IB "$D/shop-Codex.py" "$q" v84 priced verbs joint pricedrop
bash "$A/v84-plan/compare-Codex.sh" "$q" pricedrop
bash "$D/panels-Codex.sh" "$q" pricedrop
python3 -IB "$D/panels-Codex.py" "$q" pricedrop
mkdir "$q/selected"
cp -ar "$q"/{arms,sources.json} "$q/selected/"
bash "$P/checks-Codex.sh" "$q" priced
bash "$D/history-Codex.sh" "$q/selected" pricedrop
python3 -IB "$B/installed-Codex.py" "$q/selected/retained-pricedrop/features" > "$q/development.json"
python3 -IB "$B/blind-Codex.py" "$q" "$A/../agent.py"
cmp "$q/blind-Codex.json" "$B/blind-Codex.json"
cmp "$q/blind-Codex.json.xz" "$B/blind-Codex.json.xz"
python3 -IB "$B/verify-Codex.py" "$q" > "$q/validation.json"
cmp "$q/validation.json" "$B/validation-Codex.json"
