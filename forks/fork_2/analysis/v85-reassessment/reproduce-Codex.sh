#!/usr/bin/env bash
# Run from private/oro with the pinned v84 installed and a fresh scratch directory.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v85-plan
D=$A/v85-reassessment
q=$(mktemp -d)
u=$q/selected
echo "Trial data in $q"
python3 -IB "$P/trials-Codex.py" "$q"
python3 -IB "$A/v74-plan/prepare-Codex.py" "$q"
python3 -IB "$D/trials-Codex.py" "$q"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$q/review"
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py > "$q/store.log" 2>&1)
bash "$D/focused-Codex.sh" "$q"
python3 -IB "$D/cross-Codex.py" "$q"
python3 -IB "$D/adverse-Codex.py" "$q"
python3 -IB "$D/shop-Codex.py" "$q" v84 priced verbs joint pricedrop
python3 -IB "$D/cancellation-Codex.py" "$q"
mkdir "$u"
cp -ar "$q"/{arms,sources.json,review,store.log} "$u/"
bash "$A/v84-plan/compare-Codex.sh" "$u" pricedrop
bash "$D/panels-Codex.sh" "$u" pricedrop
python3 -IB "$D/panels-Codex.py" "$u" pricedrop
bash "$P/checks-Codex.sh" "$q" priced
bash "$D/history-Codex.sh" "$u" pricedrop
python3 -IB "$D/verify-Codex.py" "$q"
cmp "$D/shop-Codex.json.xz" "$q/shop-Codex.json.xz"
cmp "$D/audit-Codex.json" "$q/audit-Codex.json"
