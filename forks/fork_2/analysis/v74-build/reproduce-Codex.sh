#!/usr/bin/env bash
# From private/oro at the v74 freeze, with matching historical archives and peers.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v74-plan
T=$A/v74-build
K=$(mktemp -d)
echo "Offline v74 check in $K"
W=$K/work
mkdir "$W" "$W/arms"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$W/review"
(cd "$W/review/problem_pack" && python3 -IB test_simstore.py >"$K/store.log" 2>&1)
grep -Fq 'solved 23 of 23' "$K/store.log"
python3 -IB "$D/trials-Codex.py" "$K/safe" k v73 u uk
python3 -IB "$T/implement-Codex.py" "$K/fix"
cmp "$K/fix/arms/k.py" forks/fork_2/agent_v74.py
for path in "$K/safe" "$K/fix";do python3 -IB "$D/prepare-Codex.py" "$path";done
cp "$K/safe/arms/k.py" "$W/arms/k.py"
cp "$K/fix/arms/k.py" "$W/arms/fixed.py"
for a in v73 k fixed;do
    bash "$T/paired-Codex.sh" "$W" "$a"
    python3 -IB "$T/stress-Codex.py" "$W/review" "$a" > "$W/stress-results-$a.json"
    python3 -IB "$T/baskets-Codex.py" "$W/arms/$a.py" > "$W/baskets-$a.json"
done
python3 -IB "$T/expiry-Codex.py" "$K/fix/arms/k.py" > "$W/expiry.json"
bash "$D/retain-Codex.sh" "$K/safe" k stores histories contacts supplies bookbinding woodwork darkroom recorded dependencies team gates build
python3 -IB "$D/history-Codex.py" "$K/safe" k >"$K/safe/history.log"
bash "$T/regress-Codex.sh" "$K/fix"
cp "$T/first-Codex.json" "$K/development.json"
cp "$T/development-Codex.json" "$K/final.json"
python3 -IB "$T/verify-Codex.py" "$K" --frozen > "$K/validation.json"
cmp "$K/validation.json" "$T/validation-Codex.json"
cmp "$K/changes.json.xz" "$T/changes-Codex.json.xz"
