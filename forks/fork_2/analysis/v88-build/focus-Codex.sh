#!/usr/bin/env bash
# Compare independently generated inputs and all per-visit observations with the pinned trials.
set -euo pipefail
D=forks/fork_2/analysis/v88-plan
w=$1/focused
mkdir -p "$w/arms"
cp "$1"/arms/*.py "$w/arms/"
python3 -IB "$D/equivalence-Codex.py" "$w" current87 paired88 final88 terms88 word delivery88 edit88 widescope88
python3 -IB "$D/equivalence-Codex.py" "$w"
for k in transfer protected revision;do python3 -IB "$D/$k-Codex.py" "$w";done
for k in equivalence transfer protected revision;do
    cmp "$w/$k-Codex.json" "$D/$k-Codex.json"
    cmp "$w/$k-Codex.json.xz" "$D/$k-Codex.json.xz"
done
python3 -IB "$D/annotations-Codex.py" "$w" > "$w/annotations-Codex.json"
cmp "$D/annotations-Codex.json" "$w/annotations-Codex.json"
echo 'Verified all focused comparisons.'
