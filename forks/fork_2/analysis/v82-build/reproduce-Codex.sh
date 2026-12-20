#!/usr/bin/env bash
# From private/oro at this freeze, using Python 3.12 and matching archives and peer inventory.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v82-plan
H=$A/v82-build
root=$(mktemp -d)
q=$root/work
echo "$root"
python3 -IB "$H/verify-Codex.py" --frozen
python3 -IB "$P/verify-Codex.py" --archive
bash "$P/prepare-Codex.sh" "$q"
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py >"$q/store.log" 2>&1)
bash "$P/compare-Codex.sh" "$q" scoped
bash "$P/holds-Codex.sh" "$q"
python3 -IB "$A/v73-plan/study-Codex.py" "$q" histories all verified > "$q/adverse-histories.json"
bash "$P/products-Codex.sh" "$q"
python3 -IB "$P/paths-Codex.py" "$q" >"$q/paths.json"
python3 -IB "$H/aquatics-Codex.py" "$q" v81 scoped verified trust
bash "$P/checks-Codex.sh" "$q" scoped
cp "$H/development-Codex.json" "$root/development.json"
cp "$H/team-Codex.txt" "$root/team.txt"
python3 -IB "$H/verify-Codex.py" "$root" > "$root/validation.json"
cmp "$H/validation-Codex.json" "$root/validation.json"
cmp "$H/holdouts-Codex.json.xz" "$q/holdouts-Codex.json.xz"
