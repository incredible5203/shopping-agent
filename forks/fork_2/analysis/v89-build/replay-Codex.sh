#!/usr/bin/env bash
# Run in private/oro at this revision. Use the same peer inventory and local recordings.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v85-plan
D=$A/v89-plan
E=$A/v88-plan
v=forks/fork_2/agent_v88.py
w=$(mktemp -d)
echo "Scratch directory $w"
python3 -IB "$A/v88-build/verify-Codex.py" --frozen
python3 -IB "$P/trials-Codex.py" "$w" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w"
python3 -IB "$E/trials-Codex.py" "$w" terms88
python3 -IB "$D/trials-Codex.py" "$w" base88 amount factual joint89 permanent revision both89 three89 pricechange
H=$A/v89-build
bash "$H/focus-Codex.sh" "$w" pairs field closure cross boundaries overlap
python3 -IB "$H/tidelog-Codex.py" "$w" "$w/arms/joint89.py"
for suffix in json json.xz;do cmp "$w/tidelog-Codex.$suffix" "$H/tidelog-Codex.$suffix";done
mkdir "$w/targeted"
cp -r "$w/arms" "$w/targeted/"
bash "$D/retention-Codex.sh" "$w/targeted"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" joint89
bash "$D/panels-Codex.sh" "$w" joint89
python3 -IB "$D/panels-Codex.py" "$w" joint89
sed 's@"$M/recorded-Codex.py"@"$root/../recorded-Codex.py"@' "$P/regress-Codex.sh" > "$w/regress-Codex.sh"
sed "s@^G=runpy.*@G=runpy.run_path('$E/trials-Codex.py')@;s/agent_v84.py/agent_v87.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" terms88
sed "s@^G=runpy.*@G=runpy.run_path('$D/trials-Codex.py')@;s/agent_v84.py/agent_v88.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" joint89
python3 -IB "$A/v85-build/installed-Codex.py" "$w/retained-joint89/features" > "$w/development.json"
python3 -IB "$H/verify-Codex.py" "$w" "$w/retained-terms88" > "$w/validation.json"
cmp "$w/validation.json" "$H/validation-Codex.json"
