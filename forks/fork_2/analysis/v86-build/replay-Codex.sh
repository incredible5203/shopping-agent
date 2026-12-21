#!/usr/bin/env bash
# Run in private/oro with the local archives. Inputs are never sent to a service.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v85-plan
D=$A/v85-reassessment
N=$A/v86-plan
w=$(mktemp -d)
echo "Scratch directory $w"
python3 -IB "$A/v85-build/verify-Codex.py" --frozen
python3 -IB "$P/trials-Codex.py" "$w" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w"
python3 -IB "$D/trials-Codex.py" "$w"
python3 -IB "$N/trials-Codex.py" "$w" control attributed
I=$A/v86-build
bash "$I/focus-Codex.sh" "$w"
python3 -IB "$I/orchard-Codex.py" "$w"
cmp "$I/orchard-Codex.json.xz" "$w/orchard-Codex.json.xz"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" attributed
bash "$N/panels-Codex.sh" "$w" attributed
python3 -IB "$N/panels-Codex.py" "$w"
cmp "$N/panels-Codex.json" "$w/panels-Codex.json"
bash "$D/history-Codex.sh" "$w" pricedrop
sed "s@^G=runpy.*@G=runpy.run_path('$N/trials-Codex.py')\nG['pin']=G['S']['BASE']@;s/agent_v84.py/agent_v85.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" attributed
python3 -IB "$N/history-Codex.py" "$w/retained-pricedrop" "$w/retained-attributed" > "$w/history.json"
python3 -IB "$A/v85-build/installed-Codex.py" "$w/retained-attributed/features" > "$w/development.json"
python3 -IB "$I/verify-Codex.py" "$w" "$w/retained-pricedrop" > "$w/validation.json"
cmp "$w/validation.json" "$I/validation-Codex.json"
