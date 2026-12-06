#!/bin/sh
# Recreate the earlier agent copies that some r15 probes compare against.
# They are not committed because Git already holds their exact bytes.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../.." && pwd)
git_show() { git -C "$REPO" -c safe.directory="$REPO" show "$1" > "$2"; }
mkdir -p "$HERE/review-mixed/old/x0" "$HERE/review-mixed/old/x1" "$HERE/review-multi/old/m0" "$HERE/review-multi/old/m1" "$HERE/review-multi/old16/m0" "$HERE/review-multi/old16/m1" "$HERE/review-single/old"
git_show 5963aa9:implementations/mixed_adaptive/agent.py       "$HERE/review-mixed/old/x0/agent.py"
git_show 5963aa9:implementations/mixed_adaptive/agent.py       "$HERE/review-mixed/old/x0_v17.py"
git_show 5963aa9:implementations/mixed_adaptive/alternate.py   "$HERE/review-mixed/old/x1/agent_v1.py"
git_show 5963aa9:implementations/mixed_adaptive/alternate.py   "$HERE/review-mixed/old/x1_v15.py"
git_show 5963aa9:implementations/multi_optimizer/agent.py      "$HERE/review-multi/old/m0/agent.py"
git_show 5963aa9:implementations/multi_optimizer/alternate.py  "$HERE/review-multi/old/m1/agent_v1.py"
git_show 11fa34d:implementations/multi_optimizer/agent.py      "$HERE/review-multi/old16/m0/agent.py"
git_show 11fa34d:implementations/multi_optimizer/alternate.py  "$HERE/review-multi/old16/m1/agent_v1.py"
git_show 5963aa9:implementations/single_precision/agent.py     "$HERE/review-single/old/S0_v17.py"
git_show 5963aa9:implementations/single_precision/alternate.py "$HERE/review-single/old/S1_v15.py"
echo "restored 10 earlier agent copies under $HERE"
