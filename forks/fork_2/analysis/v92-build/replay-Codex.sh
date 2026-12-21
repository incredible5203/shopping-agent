#!/usr/bin/env bash
# Run in a disposable checkout of this build in private/oro with the original local recordings.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v85-plan
D=$A/v92-plan
E=$A/v91-plan
H=$A/v92-build
w=$(mktemp -d)
echo "Scratch directory $w"
bash "$D/verify-Codex.sh" > "$w/verified-decision.log"
python3 -IB "$H/implement-Codex.py"
python3 -IB "$P/trials-Codex.py" "$w" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w"
python3 -IB "$E/trials-Codex.py" "$w" sender91
python3 -IB "$D/trials-Codex.py" "$w" base91 terms92
cmp "$w/arms/terms92.py" forks/fork_2/agent.py
python3 -IB "$H/execution-Codex.py" forks/fork_2/agent.py
bash "$H/focus-Codex.sh" "$w" coastal mix survival cross types
for area in contracts targeted;do
    mkdir -p "$w/$area/arms"
    cp "$w/arms/"{base91,terms92}.py "$w/$area/arms/"
done
python3 -IB "$H/contracts-Codex.py" "$w/contracts"
python3 -IB "$H/lamps-Codex.py" "$w/contracts"
mkdir -p "$w/time"
cp -r "$w/contracts/arms" "$w/time/arms"
python3 -IB "$H/timing-Codex.py" "$w/time"
# Elapsed samples vary. Verify the archived distribution separately from the fresh deadline check.
cp "$H"/timing-Codex.json* "$w/contracts/"
bash "$D/retention-Codex.sh" "$w/targeted"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" terms92
bash "$D/panels-Codex.sh" "$w" terms92
python3 -IB "$D/panels-Codex.py" "$w" terms92
sed 's@"$M/recorded-Codex.py"@"$root/../recorded-Codex.py"@' "$P/regress-Codex.sh" > "$w/regress-Codex.sh"
sed "s@^G=runpy.*@G=runpy.run_path('$E/trials-Codex.py')@;s/agent_v84.py/agent_v90.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" sender91
sed "s@^G=runpy.*@G=runpy.run_path('$D/trials-Codex.py')@;s/agent_v84.py/agent_v91.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" terms92
python3 -IB "$A/v85-build/installed-Codex.py" "$w/retained-terms92/features" > "$w/development.json"
python3 -IB "$H/verify-Codex.py" "$w" "$w/retained-sender91" > "$w/validation.json"
cmp "$w/validation.json" "$H/validation-Codex.json"
