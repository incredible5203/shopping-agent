#!/usr/bin/env bash
# Run in private/oro at this revision. Use the same peer inventory and local recordings.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v85-plan
D=$A/v90-plan
E=$A/v89-plan
v=forks/fork_2/agent_v89.py
w=$(mktemp -d)
echo "Scratch directory $w"
python3 -IB "$A/v89-build/verify-Codex.py" --frozen
python3 -IB "$P/trials-Codex.py" "$w" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w"
python3 -IB "$E/trials-Codex.py" "$w" joint89
python3 -IB "$D/trials-Codex.py" "$w"
H=$A/v90-build
bash "$D/verify-Codex.sh" > "$w/plan-archive.log"
bash "$H/focus-Codex.sh" "$w" field scope-check coastal other change-wait cart-cross cross
python3 -IB "$H/bench-Codex.py" "$w" "$w/arms/wait90.py"
for suffix in json json.xz;do cmp "$w/bench-Codex.$suffix" "$H/bench-Codex.$suffix";done
mkdir "$w/targeted"
cp -r "$w/arms" "$w/targeted/"
bash "$D/retention-Codex.sh" "$w/targeted"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" wait90
bash "$D/panels-Codex.sh" "$w" wait90
python3 -IB "$D/panels-Codex.py" "$w" wait90
sed 's@"$M/recorded-Codex.py"@"$root/../recorded-Codex.py"@' "$P/regress-Codex.sh" > "$w/regress-Codex.sh"
sed "s@^G=runpy.*@G=runpy.run_path('$E/trials-Codex.py')@;s/agent_v84.py/agent_v88.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" joint89
sed "s@^G=runpy.*@G=runpy.run_path('$D/trials-Codex.py')@;s/agent_v84.py/agent_v89.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" wait90
python3 -IB "$A/v85-build/installed-Codex.py" "$w/retained-wait90/features" > "$w/development.json"
python3 -IB "$H/verify-Codex.py" "$w" "$w/retained-joint89" > "$w/validation.json"
cmp "$w/validation.json" "$H/validation-Codex.json"
