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
python3 -IB "$N/trials-Codex.py" "$w" control direction attributed coupled unsafe sticky stop revised scoped limited strict
python3 -IB "$N/trials-Codex.py" "$w" carry united
python3 -IB "$N/coverage-Codex.py" "$w" implicit control direction attributed coupled
python3 -IB "$N/coverage-Codex.py" "$w" explicit control attributed single multiple carry united
python3 -IB "$N/renewal-Codex.py" "$w"
python3 -IB "$D/shop-Codex.py" "$w" control direction attributed coupled
python3 -IB "$N/repeat-stop-Codex.py" "$w" attributed united
for k in shop more blind envelope;do
    python3 -IB "$N/$k-stop-Codex.py" "$w" control attributed united
done
python3 -IB "$N/compare-stop-Codex.py" "$w" attributed
python3 -IB "$N/after-freeze-Codex.py" "$w"
cmp "$N/after-freeze-Codex.json.xz" "$w/after-freeze-Codex.json.xz"
bash "$N/requirements-Codex.sh" "$w"
python3 -IB "$N/recovery-Codex.py" > "$w/recovery.json"
for k in arrival arrival-histories;do
    python3 -IB "$N/$k-Codex.py" "$w"
    cmp "$w/$k-Codex.json" "$N/$k-Codex.json"
    cmp "$w/$k-Codex.json.xz" "$N/$k-Codex.json.xz"
done
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" attributed
bash "$N/panels-Codex.sh" "$w" attributed
python3 -IB "$N/panels-Codex.py" "$w"
cmp "$N/panels-Codex.json" "$w/panels-Codex.json"
python3 -IB "$N/evidence-Codex.py" "$w"
cmp "$w/cases-Codex.json.xz" "$N/cases-Codex.json.xz"
cmp "$w/audit-Codex.json" "$N/audit-Codex.json"
bash "$D/history-Codex.sh" "$w" pricedrop
sed "s@^G=runpy.*@G=runpy.run_path('$N/trials-Codex.py')\nG['pin']=G['S']['BASE']@;s/agent_v84.py/agent_v85.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" attributed
python3 -IB "$N/history-Codex.py" "$w/retained-pricedrop" "$w/retained-attributed" > "$w/retained-Codex.json"
cmp "$w/retained-Codex.json" "$N/retained-Codex.json"
