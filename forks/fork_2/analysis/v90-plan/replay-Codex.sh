#!/usr/bin/env bash
# Full offline replay from private/oro with the measured peers and original archives.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v90-plan
v=forks/fork_2/agent_v89.py
w=$(mktemp -d)
echo "Scratch directory $w"
python3 -IB "$A/v85-plan/trials-Codex.py" "$w" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w"
python3 -IB "$D/trials-Codex.py" "$w"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" wait90
bash "$D/panels-Codex.sh" "$w" wait90
python3 -IB "$D/panels-Codex.py" "$w" wait90
bash "$D/selected-Codex.sh" "$w" wait90
python3 -IB "$D/checks-Codex.py" "$w"
cmp "$D/checks-Codex.json" "$w/checks-Codex.json"
mkdir -p "$w/targeted/arms"
cp "$w/arms/"{wait90,base89}.py "$w/targeted/arms/"
bash "$D/retention-Codex.sh" "$w/targeted"
for k in edits dialogue weaving shops;do cmp "$A/v89-plan/retention-$k.json" "$w/targeted/retention-$k.json";done
for f in "$D"/retention-*.json*;do cmp "$w/targeted/${f##*/}" "$f";done
p=$w/price
mkdir "$p"
python3 -IB "$D/ceiling-run-Codex.py" "$p" "$v" patch,paired controls novel envelope authority interrupted schedule stock
python3 -IB "$D/ceiling-run-Codex.py" "$p" "$v" base,patch,paired words speech
python3 -IB "$D/ceiling-run-Codex.py" "$p" "$v" verified,suspended,guarded,release,mandate speech
python3 -IB "$D/ceiling-run-Codex.py" "$p" "$v" repeat words speech controls schedule novel envelope authority
for part in check trace repeat;do python3 -IB "$D/ceiling-$part-Codex.py" "$p" "$v" build;done
for f in "$D"/ceiling-*.json*;do cmp "$p/${f##*/}" "$f";done
python3 -IB "$D/denial-Codex.py" "$p" "$v" run
for f in "$D"/denial-Codex.json*;do cmp "$p/${f##*/}" "$f";done
for k in change change-alias caption caption-stress change-wait current-only field scope-check cross coastal other cart-cross;do
    q=$w/test-$k
    mkdir -p "$q/arms"
    cp "$w/arms/"{base89,slim,scope,stretch,wide,waiver,wait90,repeat90,paired,label}.py "$q/arms/"
    python3 -IB "$D/$k-Codex.py" "$q"
    for f in "$D/$k"-Codex.json*;do cmp "$q/${f##*/}" "$f";done
done
bash "$D/verify-Codex.sh"
