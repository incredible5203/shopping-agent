#!/usr/bin/env bash
# Use a clean checkout of this decision with the matching local archives.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v100-plan
if test "${1:-}" = --check;then
  bash "$A/v99-build/replay-Codex.sh" --check
  python3 -IB "$J/routes-Codex.py" --check
  for check in profile index;do python3 -IB "$J/$check-Codex.py" --check;done
  for check in repeat verify gates;do python3 -IB "$J/$check-Codex.py";done
  exit
fi
q=$(mktemp -d)
echo "Replay in $q"
mkdir "$q/repeat"
python3 -IB "$J/trials-Codex.py" "$q"
python3 -IB "$J/profile-Codex.py"
python3 -IB "$J/profile-Codex.py" --repeat "$q/repeat"
python3 -IB "$J/repeat-Codex.py" "$q/repeat" --capture
for check in index ledger first routes;do python3 -IB "$J/$check-Codex.py";done
python3 -IB "$J/contrast-Codex.py" "$q" base99 reply joint
for check in path shipping follow headroom wording;do python3 -IB "$J/$check-Codex.py" "$q";done
for check in screen full retained;do python3 -IB "$J/$check-Codex.py" "$q" reply;done
python3 -IB "$J/retry-Codex.py" "$q"
python3 -IB "$J/supplement-Codex.py" --capture
python3 -IB "$J/verify-Codex.py" --capture
bash "$A/v74-plan/retain-Codex.sh" "$q" reply team gates build
python3 -IB "$J/gates-Codex.py" "$q" --capture
