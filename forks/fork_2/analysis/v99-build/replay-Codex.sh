#!/usr/bin/env bash
# Run in private/oro at the v99 freeze with the original local fixtures.
set -euo pipefail
F=forks/fork_2
a=$F/analysis
b=$a/v99-build
if test "${1:-}" = --check;then
  python3 -IB "$b/verify-Codex.py" --frozen
  exit
fi
ref=$(realpath "${1:?Supply the v98 retained-wait98 directory with its complete observations}")
q=$(mktemp -d)
h=$q/retained-carry99
echo "Replay in $q"
python3 -IB "$a/v85-plan/trials-Codex.py" "$q" --archive
python3 -IB "$a/v74-plan/prepare-Codex.py" "$q"
python3 -IB "$b/implement-Codex.py" "$q"
python3 -IB "$b/prepare-Codex.py" "$q"
M=winners/research/race57-59-claude-review
python3 -IB "$M/verify.py" --prepare "$q/review" > "$q/prepare.log" 2>&1
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py > "$q/store.log" 2>&1)
bash "$a/v84-plan/compare-Codex.sh" "$q" carry99 > "$q/broad.log" 2>&1
python3 -IB "$b/focus-Codex.py" "$q"
python3 -IB "$b/caption-Codex.py" "$q"
python3 -IB "$b/stress-Codex.py" "$q"
python3 -IB "$b/continuation-Codex.py" "$q/arms/carry99.py"
python3 -IB "$b/interval-Codex.py" "$q"
bash "$b/retained-Codex.sh" "$q" "$ref"
python3 -IB "$b/physical-Codex.py" "$q"
python3 -IB "$b/authority-Codex.py" "$q"
python3 -IB "$b/physical-Codex.py" "$q" --mix
python3 -IB "$a/v85-build/installed-Codex.py" "$h/features" > "$q/development.json"
python3 -IB "$b/verify-Codex.py" "$q" "$ref"
