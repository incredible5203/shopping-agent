#!/usr/bin/env bash
# From private/oro at the decision commit, in an isolated checkout with the original fixtures.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v99-plan
bash "$A/v98-build/replay-Codex.sh" --check
if test "${1:-}" = --check;then
  python3 -IB "$J/profile-Codex.py" --check
  python3 -IB "$J/repeat-Codex.py"
  python3 -IB "$J/index-Codex.py" --check
  python3 -IB "$J/verify-Codex.py"
  python3 -IB "$J/gates-Codex.py"
  exit
fi
q=$(mktemp -d)
echo "Trials under $q"
mkdir "$q/repeat"
python3 -IB "$J/trials-Codex.py" "$q"
python3 -IB "$J/profile-Codex.py"
python3 -IB "$J/profile-Codex.py" --repeat "$q/repeat"
python3 -IB "$J/repeat-Codex.py" "$q/repeat" --capture
python3 -IB "$J/index-Codex.py"
python3 -IB "$J/first-Codex.py"
python3 -IB "$J/contrast-Codex.py" "$q" base98 pair joint narrow carry
python3 -IB "$J/challenge-Codex.py" "$q" base98 scan quote fixed price pair joint narrow carry link
python3 -IB "$J/path-Codex.py" "$q"
for arm in joint narrow carry;do
  python3 -IB "$J/screen-Codex.py" "$q" "$arm"
  python3 -IB "$J/full-Codex.py" "$q" "$arm"
done
python3 -IB "$J/retained-Codex.py" "$q" carry
python3 -IB "$J/verify-Codex.py" --capture
bash "$A/v74-plan/retain-Codex.sh" "$q" carry team gates build
python3 -IB "$J/gates-Codex.py" "$q" --capture
