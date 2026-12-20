#!/usr/bin/env bash
# Run from private/oro at the v80 freeze under Python 3.12 with the same peer inventory.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v80-plan
H=$A/v80-build
z=$(mktemp -d)
q=$z/work
echo "v80 controls in $z"
python3 -IB "$H/verify-Codex.py" --frozen
bash "$P/prepare-Codex.sh" "$q"
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py >"$q/store.log" 2>&1)
bash "$H/regression-Codex.sh" "$q"
for name in lighting packs;do python3 -IB "$H/$name-Codex.py" "$q" v79 ftnvp always replace;done
if [[ ${1:-} == panels ]];then
    python3 -IB "$H/verify-Codex.py" "$z" --panels > "$z/panels.json"
else
    bash "$P/checks-Codex.sh" "$q" ftnvp
    cp "$H/development-Codex.json" "$z/development.json"
    cp "$H/team-Codex.txt" "$z/team.txt"
    python3 -IB "$H/verify-Codex.py" "$z" > "$z/validation.json"
    cmp "$H/validation-Codex.json" "$z/validation.json"
fi
cmp "$H/holdouts-Codex.json.xz" "$q/holdouts-Codex.json.xz"
