#!/usr/bin/env bash
# Run from private/oro at the decision commit, with the original peers and local archives.
set -euo pipefail
A=forks/fork_2/analysis
M=$A/v75-plan
D=$A/v74-plan
K=$(mktemp -d)
echo "Offline v75 trials in $K"
python3 -IB "$A/v74-build/verify-Codex.py" --frozen
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$K/review"
(cd "$K/review/problem_pack" && python3 -IB test_simstore.py >"$K/store.log" 2>&1)
grep -Fq 'solved 23 of 23' "$K/store.log"
python3 -IB "$M/trials-Codex.py" "$K" v74 i q iq is qs iqs s a d g iqsg t
for arm in v74 t s;do bash "$M/selected-Codex.sh" "$K" "$arm";done
bash "$M/panel-Codex.sh" "$K" iqs stress pack baskets expiry permission new duties fresh conflict
bash "$M/panel-Codex.sh" "$K" a stress pack
bash "$M/panel-Codex.sh" "$K" d baskets permission
for arm in i q iq is qs;do bash "$M/panel-Codex.sh" "$K" "$arm" stress baskets;done
for arm in iqs g iqsg;do python3 -IB "$M/meaning-Codex.py" "$K/arms/$arm.py" > "$K/meaning-$arm.json";done
python3 -IB "$M/limits-Codex.py" "$K/arms/iqsg.py" > "$K/limits-iqsg.json"
python3 -IB "$M/late-Codex.py" "$K" v74 t a
python3 -IB "$M/branch-Codex.py" "$K" v74 s t a > "$K/branch.json"
python3 -IB "$M/steps-Codex.py" "$K/review" > "$K/expanded.json"
python3 -IB "$M/interaction-Codex.py" "$K/review" > "$K/coupled.json"
python3 -IB "$M/verify-Codex.py" "$K" --short > "$K/panels.json"
cmp "$K/outcomes.json.xz" "$M/outcomes-Codex.json.xz"
if [[ ${1:-} == panels ]];then exit;fi
python3 -IB "$M/trials-Codex.py" "$K/checked" v73 t
python3 -IB "$D/prepare-Codex.py" "$K/checked"
bash "$M/regress-Codex.sh" "$K/checked" t
python3 -IB "$M/verify-Codex.py" "$K" > "$K/audit.json"
cmp "$K/audit.json" "$M/audit-Codex.json"
