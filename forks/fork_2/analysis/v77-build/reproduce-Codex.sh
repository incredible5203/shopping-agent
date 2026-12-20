#!/usr/bin/env bash
# Run in private/oro at the decision freeze. Supply the original peers and local archives.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v77-plan
H=$A/v77-build
z=$(mktemp -d)
q=$z/work
echo "Checking v77 in $z"
python3 -IB "$H/verify-Codex.py" --frozen
bash "$P/prepare-Codex.sh" "$q"
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py >"$q/store.log" 2>&1)
python3 -IB "$H/trials-Codex.py" "$q" marker plain
bash "$H/panels-Codex.sh" "$q"
python3 -IB "$H/textiles-Codex.py" "$q" v76 answered
python3 -IB "$H/combine-Codex.py" "$q" marker plain
python3 -IB "$H/press-Codex.py" "$q" v76 answered marker plain
python3 -IB "$H/confirm-Codex.py" "$q" plain
mkdir -p "$q/revised/arms"
cp "$q/arms/"{plain,v76}.py "$q/revised/arms/"
cp -a "$q/review" "$q/revised/"
bash "$P/selected-Codex.sh" "$q/revised" plain
if [[ ${1:-} == panels ]];then
    python3 -IB "$H/verify-Codex.py" "$z" --panels > "$z/panels.json"
else
    bash "$H/checks-Codex.sh" "$q" plain
    cp "$H/development-Codex.json" "$z/development.json"
    cp "$H/team-Codex.txt" "$z/team.txt"
    python3 -IB "$H/verify-Codex.py" "$z" > "$z/validation.json"
    cmp "$H/validation-Codex.json" "$z/validation.json"
fi
cmp "$H/holdouts-Codex.json.xz" "$q/holdouts.json.xz"
