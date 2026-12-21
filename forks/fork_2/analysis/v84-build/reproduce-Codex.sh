#!/usr/bin/env bash
# From private/oro with the pinned references, Python 3.12 and local archives.
set -euo pipefail
A=forks/fork_2/analysis
V=$A/v84-plan
X=$A/v84-build
q=$(mktemp -d)
j=$q/broad
echo "v84 build directory $q"
python3 -IB "$X/verify-Codex.py" --frozen
python3 -IB "$A/v83-build/verify-Codex.py" --frozen
python3 -IB "$V/trials-Codex.py" "$q"
python3 -IB "$A/v74-plan/prepare-Codex.py" "$q"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$q/review"
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py >"$q/store.log" 2>&1)
mkdir -p "$j"
cp -ar "$q"/{arms,sources.json,review,store.log} "$j/"
python3 -IB "$V/panels-Codex.py" "$q"
python3 -IB "$V/panels-Codex.py" "$q" v83 slim psthda
for n in edges continuation contracts terms recipient;do
    python3 -IB "$V/$n-Codex.py" "$q"
done
python3 -IB "$V/recipient-audit-Codex.py" "$q" >"$q/recipient-Codex.json"
cmp "$q/recipient-Codex.json" "$V/recipient-Codex.json"
cmp "$q/recipient-Codex.json.xz" "$V/recipient-Codex.json.xz"
bash "$V/compare-Codex.sh" "$q" slim
bash "$V/compare-Codex.sh" "$j" psthda
python3 -IB "$V/verify-Codex.py" "$q" --panels >"$q/decision.json"
python3 -IB "$X/journals-Codex.py" "$q" v83 slim psthda block prefix
bash "$V/checks-Codex.sh" "$q" slim
bash "$V/checks-Codex.sh" "$j" psthda
cp "$X/development-Codex.json" "$q/development.json"
cp "$X/team-Codex.txt" "$q/team.txt"
python3 -IB "$X/verify-Codex.py" "$q" >"$q/validation.json"
cmp "$X/validation-Codex.json" "$q/validation.json"
cmp "$X/holdouts-Codex.json.xz" "$q/holdouts-Codex.json.xz"
