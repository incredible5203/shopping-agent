#!/usr/bin/env bash
# Run in a disposable checkout of this build in private/oro with the original local recordings.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v85-plan
D=$A/v91-plan
E=$A/v90-plan
H=$A/v91-build
w=$(mktemp -d)
echo "Scratch directory $w"
bash "$D/verify-Codex.sh" > "$w/plan-archive.log"
python3 -IB "$H/implement-Codex.py"
python3 -IB "$P/trials-Codex.py" "$w" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w"
python3 -IB "$E/trials-Codex.py" "$w" wait90
python3 -IB "$D/trials-Codex.py" "$w" base90 sender91
cmp "$w/arms/sender91.py" forks/fork_2/agent.py
bash "$H/focus-Codex.sh" "$w" coastal mix survival cross types
for area in contracts targeted;do
    mkdir -p "$w/$area/arms"
    cp "$w/arms/"{base90,sender91}.py "$w/$area/arms/"
done
python3 -IB "$H/contracts-Codex.py" "$w/contracts"
python3 -IB "$H/paper-Codex.py" --collect "$w/contracts"
python3 -IB "$H/paper-check-Codex.py" "$w/contracts"
bash "$D/retention-Codex.sh" "$w/targeted"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" sender91
bash "$D/panels-Codex.sh" "$w" sender91
python3 -IB "$D/panels-Codex.py" "$w" sender91
sed 's@"$M/recorded-Codex.py"@"$root/../recorded-Codex.py"@' "$P/regress-Codex.sh" > "$w/regress-Codex.sh"
sed "s@^G=runpy.*@G=runpy.run_path('$E/trials-Codex.py')@;s/agent_v84.py/agent_v89.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" wait90
sed "s@^G=runpy.*@G=runpy.run_path('$D/trials-Codex.py')@;s/agent_v84.py/agent_v90.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" sender91
python3 -IB "$A/v85-build/installed-Codex.py" "$w/retained-sender91/features" > "$w/development.json"
python3 -IB "$H/verify-Codex.py" "$w" "$w/retained-wait90" > "$w/validation.json"
cmp "$w/validation.json" "$H/validation-Codex.json"
