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
python3 -IB "$E/annotations-Codex.py" "$w" > "$w/annotations-Codex.json"
cmp "$E/annotations-Codex.json" "$w/annotations-Codex.json"
python3 -IB "$E/quantity-Codex.py" "$w"
python3 -IB "$E/orchard-cross-Codex.py" "$w"
python3 -IB "$E/spelling-Codex.py" "$w"
python3 -IB "$E/interruption-Codex.py" "$w"
for k in quantity orchard-cross spelling interruption;do
    cmp "$w/$k-Codex.json" "$E/$k-Codex.json"
    cmp "$w/$k-Codex.json.xz" "$E/$k-Codex.json.xz"
done
python3 -IB "$E/edit-Codex.py" "$v" "$w"
bash "$E/run-edits-Codex.sh" "$w" current keep again patch slim pay edit together confirmed verified
python3 -IB "$E/fresh-edit-Codex.py" "$w" current keep again patch greedy prefix slim pay edit together confirmed verified
python3 -IB "$E/score-edits-Codex.py" "$w"
python3 -IB "$E/recheck-edits-Codex.py" "$w" slim pay edit together
for k in edits-Codex.json edits-Codex.json.xz integrated-edits-Codex.json;do cmp "$E/$k" "$w/$k";done
python3 -IB "$E/customers-Codex.py" "$w" "$v" dialogue,weaving,fresh base,carry,fresh,named,wait,joint,stale,loose
python3 -IB "$E/numbers-Codex.py" "$w" "$v"
python3 -IB "$E/adjacent-Codex.py" "$w" "$v"
python3 -IB "$E/cross-payment-Codex.py" "$w" "$w/arms" "$w"
python3 -IB "$E/verify-payments-Codex.py" "$w" "$v"
for k in dialogue weaving fresh bridge-dialogue bridge-weaving bridge-fresh numbers cross-payment;do
    cmp "$w/$k-Codex.json" "$E/$k-Codex.json"
    cmp "$w/$k-Codex.json.xz" "$E/$k-Codex.json.xz"
done
python3 -IB "$E/revised-Codex.py" "$w"
python3 -IB "$E/revised-stores-Codex.py" "$w"
for k in revised-payment revised-stores;do
    cmp "$w/$k-Codex.json" "$E/$k-Codex.json"
    cmp "$w/$k-Codex.json.xz" "$E/$k-Codex.json.xz"
done
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" together
bash "$E/panels-Codex.sh" "$w" together
python3 -IB "$E/panels-Codex.py" "$w" together
cmp "$E/panels-Codex.json" "$w/panels-Codex.json"
sed 's@"$M/recorded-Codex.py"@"$root/../recorded-Codex.py"@' "$P/regress-Codex.sh" > "$w/regress-Codex.sh"
sed "s@^G=runpy.*@G=runpy.run_path('$N/trials-Codex.py')\nG['pin']=G['S']['BASE']@;s/agent_v84.py/agent_v85.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" attributed
sed "s@^G=runpy.*@G=runpy.run_path('$E/trials-Codex.py')@;s/agent_v84.py/agent_v86.py/g" "$P/recorded-Codex.py" > "$w/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$w" together
python3 -IB "$E/history-Codex.py" "$w/retained-attributed" "$w/retained-together" > "$w/retained-Codex.json"
cmp "$w/retained-Codex.json" "$E/retained-Codex.json"
for k in build.json team.txt gates.json;do cmp "$w/retained-together/$k" "$E/${k%.*}-Codex.${k#*.}";done
bash "$A/v84-plan/compare-Codex.sh" "$w" verified
bash "$E/panels-Codex.sh" "$w" verified
python3 -IB "$E/panels-Codex.py" "$w" verified
bash "$E/selected-Codex.sh" "$w" "$w/retained-together/features"
python3 -IB "$E/legacy-Codex.py" "$w/retained-attributed" "$w/retained-verified" > "$w/legacy-Codex.json"
cmp "$E/legacy-Codex.json" "$w/legacy-Codex.json"
python3 -IB "$E/selected-Codex.py" "$w"
cmp "$E/selected-Codex.json" "$w/selected-Codex.json"
for k in build.json team.txt gates.json;do cmp "$w/retained-verified/$k" "$E/selected-${k%.*}-Codex.${k#*.}";done
python3 -IB "$E/verify-Codex.py"
