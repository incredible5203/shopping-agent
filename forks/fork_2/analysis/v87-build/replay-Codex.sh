#!/usr/bin/env bash
# Run in private/oro at this revision. Use the same peer inventory and local recordings.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v85-plan
N=$A/v86-plan
E=$A/v87-plan
v=forks/fork_2/agent_v86.py
w=$(mktemp -d)
echo "Scratch directory $w"
python3 -IB "$A/v86-build/verify-Codex.py" --frozen
python3 -IB "$P/trials-Codex.py" "$w" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w"
python3 -IB "$N/trials-Codex.py" "$w" attributed
python3 -IB "$E/trials-Codex.py" "$w" current slim edit pay together confirmed verified
H=$A/v87-build
bash "$H/focus-Codex.sh" "$w"
python3 -IB "$H/pressroom-Codex.py" "$w" "$w/arms/verified.py"
cmp "$H/pressroom-Codex.json.xz" "$w/pressroom-Codex.json.xz"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" verified
bash "$E/panels-Codex.sh" "$w" verified
python3 -IB "$E/panels-Codex.py" "$w" verified
sed 's@"$M/recorded-Codex.py"@"$root/../recorded-Codex.py"@' "$P/regress-Codex.sh" > "$w/regress-Codex.sh"
sed "s@^G=runpy.*@G=runpy.run_path('$N/trials-Codex.py')\nG['pin']=G['S']['BASE']@;s/agent_v84.py/agent_v85.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" attributed
sed "s@^G=runpy.*@G=runpy.run_path('$E/trials-Codex.py')@;s/agent_v84.py/agent_v86.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" verified
python3 -IB "$A/v85-build/installed-Codex.py" "$w/retained-verified/features" > "$w/development.json"
python3 -IB "$H/verify-Codex.py" "$w" "$w/retained-attributed" > "$w/validation.json"
cmp "$w/validation.json" "$H/validation-Codex.json"
