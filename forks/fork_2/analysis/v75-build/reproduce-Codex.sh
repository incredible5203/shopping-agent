#!/usr/bin/env bash
# From private/oro at this freeze. Keep archived evidence and peer sources available.
set -euo pipefail
A=forks/fork_2/analysis
E=$A/v75-build
M=$A/v75-plan
root=$(mktemp -d)
echo "Offline v75 verification in $root"
w=$root/work
mkdir "$w"
python3 -IB "$E/verify-Codex.py" --frozen
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py >"$root/store.log" 2>&1)
python3 -IB "$M/trials-Codex.py" "$w/checked" v73 t
cmp "$w/checked/arms/t.py" forks/fork_2/agent_v75.py
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w/checked"
bash "$E/panels-Codex.sh" "$w"
python3 -IB "$E/scope-Codex.py" "$w" v74 t
xz -dc "$E/scope-Codex.json.xz" | cmp - "$w/scope-t.json"
for a in v74 t;do
    python3 -IB "$E/events-Codex.py" "$w/arms/$a.py" > "$root/events-$a.json"
    cmp "$root/events-$a.json" "$E/events-$a-Codex.json"
done
bash "$M/regress-Codex.sh" "$w/checked" t
cp "$E/development-Codex.json" "$root/development.json"
cp "$E/team-Codex.txt" "$root/team.txt"
python3 -IB "$E/verify-Codex.py" "$root" > "$root/validation.json"
cmp "$E/validation-Codex.json" "$root/validation.json"
