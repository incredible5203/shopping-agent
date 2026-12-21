#!/usr/bin/env bash
# From private/oro at the decision revision with the original offline archives and peer set.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v88-plan
v=forks/fork_2/agent_v87.py
w=$(mktemp -d)
echo "Scratch directory $w"
python3 -IB "$A/v87-build/verify-Codex.py" --frozen
python3 -IB "$A/v85-plan/trials-Codex.py" "$w" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w"
python3 -IB "$D/trials-Codex.py" "$w" current87 shared88 word terms88 paired88 final88 widescope88 delivery88 edit88
python3 -IB "$D/annotations-Codex.py" "$w" > "$w/annotations-Codex.json"
cmp "$D/annotations-Codex.json" "$w/annotations-Codex.json"
python3 -IB "$D/equivalence-Codex.py" "$w" current87 paired88 final88 terms88 word delivery88 edit88 widescope88
python3 -IB "$D/equivalence-Codex.py" "$w"
for k in transfer protected revision words words-transfer words-reader words-reserve renewal;do
    python3 -IB "$D/$k-Codex.py" "$w"
done
for k in equivalence transfer protected revision words words-transfer words-reader words-reserve renewal;do
    cmp "$w/$k-Codex.json" "$D/$k-Codex.json"
    cmp "$w/$k-Codex.json.xz" "$D/$k-Codex.json.xz"
done
python3 -IB "$D/renewal-compact-Codex.py"
python3 -IB "$D/veto-run-Codex.py" "$w" "$v" run dialogue weaving fresh numbers interrupted
for group in envelope schedule trace;do python3 -IB "$D/veto-$group-Codex.py" "$w" "$v" run;done
for f in "$D"/veto-*.json*;do cmp "$w/${f##*/}" "$f";done
mkdir "$w/targeted"
cp -r "$w/arms" "$w/targeted/"
bash "$D/retention-Codex.sh" "$w/targeted"
for f in "$D"/retention-*.json;do cmp "$w/targeted/${f##*/}" "$f";done
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
for arm in paired88 terms88 final88;do
    case "$arm" in paired88) folder=$w ;; terms88) folder=$w/scoped ;; final88) folder=$w/joint ;; esac
    if test "$folder" != "$w";then
        mkdir "$folder"
        cp -r "$w"/{arms,sources.json,review,store.log} "$folder/"
    fi
    bash "$A/v84-plan/compare-Codex.sh" "$folder" "$arm"
    bash "$D/panels-Codex.sh" "$folder" "$arm"
    python3 -IB "$D/panels-Codex.py" "$folder" "$arm"
    bash "$D/selected-Codex.sh" "$folder" "$arm"
done
python3 -IB "$D/checks-Codex.py" "$w"
cmp "$w/checks-Codex.json" "$D/checks-Codex.json"
bash "$D/verify-Codex.sh"
