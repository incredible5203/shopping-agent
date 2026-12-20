#!/usr/bin/env bash
# Run in private/oro at the freeze with Python 3.12 and the original local archives.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v81-plan
H=$A/v81-build
z=$(mktemp -d)
q=$z/work
echo "v81 controls in $z"
python3 -IB "$H/verify-Codex.py" --frozen
python3 -IB "$P/verify-Codex.py" --archive
bash "$P/prepare-Codex.sh" "$q"
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py >"$q/store.log" 2>&1)
bash "$P/compare-Codex.sh" "$q" bsqwch
python3 -IB "$P/links-Codex.py" "$q" > "$q/links.json"
for name in frames repairs;do python3 -IB "$H/$name-Codex.py" "$q" v80 bsqwch loose block;done
python3 -IB "$H/contrast-Codex.py" "$q"
if [[ ${1:-} == panels ]];then
    python3 -IB "$H/verify-Codex.py" "$z" --panels > "$z/panels.json"
else
    bash "$P/checks-Codex.sh" "$q" bsqwch
    python3 -IB "$P/cardigans-Codex.py" "$q" > "$q/cardigans.json"
    cp "$H/development-Codex.json" "$z/development.json"
    cp "$H/team-Codex.txt" "$z/team.txt"
    python3 -IB "$H/verify-Codex.py" "$z" > "$z/validation.json"
    cmp "$H/validation-Codex.json" "$z/validation.json"
fi
cmp "$H/holdouts-Codex.json.xz" "$q/holdouts-Codex.json.xz"
