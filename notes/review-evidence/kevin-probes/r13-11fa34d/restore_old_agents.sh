#!/bin/sh
# Recreate the earlier agent copies that some r13 probes compare against.
# They are not committed because Git already holds their exact bytes.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../.." && pwd)
git_show() { git -C "$REPO" -c safe.directory="$REPO" show "$1" > "$2"; }
mkdir -p "$HERE/review-mixed/old" "$HERE/review-multi/old/m0" "$HERE/review-multi/old/m0v14" "$HERE/review-multi/old/m1"
git_show 4ff492d:implementations/mixed_adaptive/agent.py       "$HERE/review-mixed/old/x0_v15.py"
git_show 4ff492d:implementations/mixed_adaptive/alternate.py   "$HERE/review-mixed/old/x1_v13.py"
git_show 4ff492d:implementations/multi_optimizer/agent.py      "$HERE/review-multi/old/m0/agent.py"
git_show 7a65782:implementations/multi_optimizer/agent.py      "$HERE/review-multi/old/m0v14/agent.py"
git_show 4ff492d:implementations/multi_optimizer/alternate.py  "$HERE/review-multi/old/m1/agent_v1.py"
git_show 4ff492d:implementations/single_precision/agent.py     "$HERE/review-single/probes/prev_S0p.py"
git_show 4ff492d:implementations/single_precision/alternate.py "$HERE/review-single/probes/prev_S1p.py"
echo "restored 7 earlier agent copies under $HERE"
