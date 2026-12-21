#!/usr/bin/env bash
# Run in private/oro at this revision. Use the same peer inventory and local recordings.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v85-plan
D=$A/v88-plan
E=$A/v87-plan
v=forks/fork_2/agent_v87.py
w=$(mktemp -d)
echo "Scratch directory $w"
python3 -IB "$A/v87-build/verify-Codex.py" --frozen
python3 -IB "$P/trials-Codex.py" "$w" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w"
python3 -IB "$E/trials-Codex.py" "$w" verified
python3 -IB "$D/trials-Codex.py" "$w" current87 shared88 word terms88 paired88 final88 widescope88 delivery88 edit88
H=$A/v88-build
bash "$H/focus-Codex.sh" "$w"
for k in meridian meridian-stop;do
    python3 -IB "$H/$k-Codex.py" "$w" "$w/arms/terms88.py"
    for suffix in json json.xz;do cmp "$w/$k-Codex.$suffix" "$H/$k-Codex.$suffix";done
done
mkdir "$w/targeted"
cp -r "$w/arms" "$w/targeted/"
bash "$D/retention-Codex.sh" "$w/targeted"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" terms88
bash "$D/panels-Codex.sh" "$w" terms88
python3 -IB "$D/panels-Codex.py" "$w" terms88
sed 's@"$M/recorded-Codex.py"@"$root/../recorded-Codex.py"@' "$P/regress-Codex.sh" > "$w/regress-Codex.sh"
sed "s@^G=runpy.*@G=runpy.run_path('$E/trials-Codex.py')@;s/agent_v84.py/agent_v86.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" verified
sed "s@^G=runpy.*@G=runpy.run_path('$D/trials-Codex.py')@;s/agent_v84.py/agent_v87.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" terms88
python3 -IB "$A/v85-build/installed-Codex.py" "$w/retained-terms88/features" > "$w/development.json"
python3 -IB "$H/verify-Codex.py" "$w" "$w/retained-verified" > "$w/validation.json"
cmp "$w/validation.json" "$H/validation-Codex.json"
