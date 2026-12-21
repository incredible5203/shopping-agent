#!/usr/bin/env bash
# Full offline replay from private/oro at this decision with the original inventory.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v89-plan
v=forks/fork_2/agent_v88.py
w=$(mktemp -d)
echo "Scratch directory $w"
python3 -IB "$A/v85-plan/trials-Codex.py" "$w" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w"
python3 -IB "$D/trials-Codex.py" "$w" base88 amount factual joint89 permanent revision both89 three89 pricechange
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" joint89
bash "$D/panels-Codex.sh" "$w" joint89
python3 -IB "$D/panels-Codex.py" "$w" joint89
bash "$D/selected-Codex.sh" "$w" joint89
python3 -IB "$D/checks-Codex.py" "$w"
cmp "$D/checks-Codex.json" "$w/checks-Codex.json"
mkdir -p "$w/targeted/arms"
cp "$w/arms/joint89.py" "$w/targeted/arms/"
bash "$D/retention-Codex.sh" "$w/targeted"
for f in "$D"/retention-*.json;do cmp "$w/targeted/${f##*/}" "$f";done
p=$w/price
mkdir "$p"
python3 -IB "$D/amount-run-Codex.py" "$p" "$v" base,patch,retained interrupted envelope schedule novel controls stock
for k in check waiver trace;do python3 -IB "$D/amount-$k-Codex.py" "$p" "$v" build;done
python3 -IB "$D/authority-probe-Codex.py" "$p" "$v" run
for f in "$D"/amount-*.json* "$D"/authority-probe-Codex.json*;do cmp "$p/${f##*/}" "$f";done
for k in revision revision-adjacent record-list locks;do python3 -IB "$D/$k-Codex.py" "$w";done
python3 -IB "$D/cross-Codex.py" "$w/cross"
cmp "$D/cross-Codex.json" "$w/cross/cross-Codex.json"
for k in pairs field closure boundaries overlap;do python3 -IB "$D/$k-Codex.py" "$w";done
for k in revision revision-adjacent record-list locks pairs field closure boundaries overlap;do
    for f in "$D/$k"-Codex.json*;do cmp "$w/${f##*/}" "$f";done
done
for f in "$D"/*-joint-Codex.json.xz;do cmp "$w/${f##*/}" "$f";done
bash "$D/verify-Codex.sh"
