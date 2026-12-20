#!/usr/bin/env bash
# Run from private/oro. A new scratch path is mandatory. Paid archives are read offline.
set -euo pipefail
D=forks/fork_2/analysis/v74-plan
L=winners/research/race59-train-Codex-2026-12-20
C=winners/research/race57-59-claude-review
J=$(realpath -m "${1:?pass a fresh scratch path}")
W=$J/review
mkdir "$J"
python3 -IB "$C/verify.py" --prepare "$W"
(cd "$W/iso/results/work" && python3 -IB formula_test.py > "$J/formula.out" && diff -u formula_test.out "$J/formula.out")
(cd "$W/iso/problems/work" && python3 -IB stability.py > "$J/stab")
grep 'disclosed more than once 98 .*more than one value seen 0' "$J/stab"
(cd "$W/problem_pack" && python3 -IB test_simstore.py > "$J/sim.log" 2>&1)
grep 'solved 23 of 23' "$J/sim.log"
python3 -IB "$D/read-feedback-Codex.py" "$W"
for name in dialogue overlap verify; do
    file=$name
    if [[ $name == verify ]]; then file=verification; fi
    python3 -IB "$L/$name-Codex.py" "$W" > "$J/$file.json"
    cmp "$J/$file.json" "$L/$file-Codex.json"
done
if [[ ${2:-} == public ]];then exit;fi
initial=(p q m r a t pq qm pqm pqmr pqmra pqmrat pr pqr pqra h u g uh uhg up uph uphg hg x ux uxg ug xg uxgp)
python3 -IB "$D/trials-Codex.py" "$J" v73 layout pa pra "${initial[@]}"
python3 -IB "$D/trials-Codex.py" "$J/check" zlayout z uz v73 u
python3 -IB "$D/trials-Codex.py" "$J/guard" d v73 u ud
python3 -IB "$D/trials-Codex.py" "$J/safe" k v73 u uk
for dir in "$J" "$J/check" "$J/guard" "$J/safe"; do
    python3 -IB "$D/prepare-Codex.py" "$dir"
done
cp "$J/check/arms/"{zlayout,z,uz}.py "$J/guard/arms/"{d,ud}.py "$J/safe/arms/"{k,uk}.py "$J/arms"
for arm in v48 v73 claude "${initial[@]}" z uz k uk;do
    python3 -IB "$D/pack-Codex.py" "$W" "$arm" > "$J/$arm.json"
done
for arm in v73 u x ux z uz k; do
    for test in fresh conflict; do
        python3 -IB "$D/$test-Codex.py" "$W" "$arm" > "$J/$test-$arm.json"
    done
done
for arm in v73 u z uz d k uk; do
    python3 -IB "$D/duties-Codex.py" "$W" "$arm" > "$J/duties-$arm.json"
done
for arm in v73 u d k uk; do
    python3 -IB "$D/permission-Codex.py" "$W" "$arm" > "$J/permission-$arm.json"
done
for arm in v73 k; do
    python3 -IB "$D/permission-Codex.py" "$W" "$arm" --holdout > "$J/new-$arm.json"
done
python3 -IB "$D/probe-Codex.py" "$W" v73 u x z uz m a g > "$J/probes.json"
python3 -IB "$D/meaning-Codex.py" "$W" > "$J/meaning.json"
cmp "$J/meaning.json" "$D/meaning-Codex.json"
python3 -IB "$D/audit-Codex.py" "$J" > "$J/audit.json"
cmp "$D/audit-Codex.json" "$J/audit.json"
cmp "$D/outcomes-Codex.json.xz" "$J/outcomes-Codex.json.xz"
if [[ ${2:-} == synthetic ]];then exit;fi
function preserve_regressions(){
    local root=$1 arm=$2
    bash "$D/retain-Codex.sh" "$root" "$arm" stores histories contacts supplies bookbinding woodwork darkroom recorded dependencies team gates build
    python3 -IB "$D/history-Codex.py" "$root" "$arm" > "$root/history.log"
}
preserve_regressions "$J" ux
preserve_regressions "$J/check" uz
preserve_regressions "$J/safe" k
python3 -IB "$D/retain-audit-Codex.py" "$J" > "$J/retention.json"
cmp "$D/retention-Codex.json" "$J/retention.json"
