#!/usr/bin/env bash
# From private/oro with Python 3.12, original archives and the pinned peer inventory.
set -euo pipefail
A=forks/fork_2/analysis
M=$A/v83-plan
root=$(mktemp -d)
q=$root/small
j=$root/work
B=$A/v83-build
echo "v83 build directory $root"
python3 -IB "$B/verify-Codex.py" --frozen
python3 -IB "$A/v82-build/verify-Codex.py" --frozen
python3 -IB "$M/trials-Codex.py" "$q"
python3 -IB "$A/v74-plan/prepare-Codex.py" "$q"
cp "$A"/../agent_v76.py "$q/arms/v76.py"
cp "$A"/../agent_v77.py "$q/arms/v77.py"
mkdir -p "$j/arms"
cp "$q"/{local,sources}.json "$j/"
cp "$q"/arms/{v73,v76,v77,v78,v79,v80,v81,v82,base,c,u58,u72,mqwax}.py "$j/arms/"
for dir in "$q" "$j";do
    python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$dir/review"
    (cd "$dir/review/problem_pack" && python3 -IB test_simstore.py >"$dir/store.log" 2>&1)
done
bash "$A/v82-plan/compare-Codex.sh" "$q" mqw
bash "$A/v82-plan/compare-Codex.sh" "$j" mqwax
bash "$M/panels-Codex.sh" "$q"
python3 -IB "$M/interaction-Codex.py" "$q"
python3 -IB "$M/paths-Codex.py" "$q" v82 mqw mqwax
python3 -IB "$M/sequence-Codex.py" "$q" v82 mqw mqwax
python3 -IB "$M/cancellation-Codex.py" "$q" v82 w mqw mqwax
python3 -IB "$M/objects-Codex.py" "$q" v82 surface mqwax combined
python3 -IB "$M/edits-Codex.py" "$q" > "$q/edits-Codex.json"
cmp "$q/edits-Codex.json" "$M/edits-Codex.json"
cmp "$q/edits-Codex.json.xz" "$M/edits-Codex.json.xz"
bash "$M/products-Codex.sh" "$q"
python3 -IB "$B/tins-Codex.py" "$q" v82 mqwax mqw prefix lock drop
bash "$M/checks-Codex.sh" "$q" mqw
bash "$M/checks-Codex.sh" "$j" mqwax
cp "$B/development-Codex.json" "$root/development.json"
cp "$B/team-Codex.txt" "$root/team.txt"
python3 -IB "$B/verify-Codex.py" "$root" >"$root/validation.json"
cmp "$B/validation-Codex.json" "$root/validation.json"
cmp "$B/holdouts-Codex.json.xz" "$q/holdouts-Codex.json.xz"
