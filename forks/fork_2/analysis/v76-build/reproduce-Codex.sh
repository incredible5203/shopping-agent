#!/usr/bin/env bash
# Run from private/oro at the freeze with the original peers and local archives available.
set -euo pipefail
A=forks/fork_2/analysis
B=$A/v76-build
D=$A/v74-plan
I=$A/v76-plan
Z=$(mktemp -d)
W=$Z/work
echo "Checking v76 in $Z"
python3 -IB "$B/verify-Codex.py" --frozen
mkdir "$W"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$W/review"
(cd "$W/review/problem_pack" && python3 -IB test_simstore.py >"$W/store.log" 2>&1)
python3 -IB "$I/trials-Codex.py" "$W" v75 layout n b u g f nf j k
for pair in checked/scopedreply final/adjacent priced/pricedrule;do
    dir=$W/${pair%/*}
    python3 -IB "$I/trials-Codex.py" "$dir" v73 "${pair#*/}"
    python3 -IB "$D/prepare-Codex.py" "$dir"
done
python3 -IB "$B/trials-Codex.py" "$W/direct" v73 directrule
cp "$W/direct/arms/directrule.py" "$W/arms/directrule.py"
python3 -IB "$D/prepare-Codex.py" "$W/direct"
xz -dc "$A/v75-build/scope-Codex.json.xz" > "$W/scope-v75.json"
bash "$B/panels-Codex.sh" "$W"
python3 -IB "$B/optics-Codex.py" "$W" v75 k
bash "$B/confirm-Codex.sh" "$W"
if [[ ${1:-} == panels ]];then
    python3 -IB "$B/verify-Codex.py" "$Z" --panels > "$Z/panels.json"
    cmp "$W/optics.json.xz" "$B/optics-Codex.json.xz"
    exit
fi
bash "$I/regress-Codex.sh" "$W/priced" pricedrule
bash "$B/regress-Codex.sh" "$W/direct" directrule
cp "$B/development-Codex.json" "$Z/development.json"
cp "$B/team-Codex.txt" "$Z/team.txt"
python3 -IB "$B/verify-Codex.py" "$Z" >"$Z/validation.json"
cmp "$W/optics.json.xz" "$B/optics-Codex.json.xz"
cmp "$Z/validation.json" "$B/validation-Codex.json"
