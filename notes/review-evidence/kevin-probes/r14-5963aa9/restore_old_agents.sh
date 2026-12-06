#!/bin/sh
# Recreate the earlier agent copies that some r14 probes compare against.
# They are not committed because Git already holds their exact bytes.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../.." && pwd)
git_show() { git -C "$REPO" -c safe.directory="$REPO" show "$1" > "$2"; }
mkdir -p "$HERE/review-mixed/old" "$HERE/review-multi/old" "$HERE/review-single/old"
git_show 11fa34d:implementations/mixed_adaptive/agent.py       "$HERE/review-mixed/old/x0_v16.py"
git_show 11fa34d:implementations/mixed_adaptive/alternate.py   "$HERE/review-mixed/old/x1_v14.py"
git_show 11fa34d:implementations/multi_optimizer/agent.py      "$HERE/review-multi/old/agent_v16.py"
git_show 11fa34d:implementations/multi_optimizer/alternate.py  "$HERE/review-multi/old/agent_v1_v14.py"
git_show 4ff492d:implementations/single_precision/agent.py     "$HERE/review-single/old/S0_v15.py"
git_show 11fa34d:implementations/single_precision/agent.py     "$HERE/review-single/old/S0_v16.py"
git_show 4ff492d:implementations/single_precision/alternate.py "$HERE/review-single/old/S1_v13.py"
git_show 11fa34d:implementations/single_precision/alternate.py "$HERE/review-single/old/S1_v14.py"
echo "restored 8 earlier agent copies under $HERE"
