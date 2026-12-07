#!/bin/sh
# Recreate the earlier agent copies that some r17 probes compare against.
# They are not committed because Git already holds their exact bytes.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../.." && pwd)
git_show() { mkdir -p "$(dirname "$2")"; git -C "$REPO" -c safe.directory="$REPO" show "$1" > "$2"; }
git_show 497a90f0:implementations/mixed_adaptive/agent.py "$HERE/review-mixed/old/x0_497.py"
git_show 4520891:implementations/mixed_adaptive/agent.py "$HERE/review-mixed/old/x0_sub.py"
git_show 497a90f0:implementations/mixed_adaptive/alternate.py "$HERE/review-mixed/old/x1_497.py"
git_show 497a90f0:implementations/multi_optimizer/agent.py "$HERE/review-multi/prev/agent_v19.py"
git_show 497a90f0:implementations/multi_optimizer/alternate.py "$HERE/review-multi/prev/alternate_v17.py"
git_show 497a90f0:implementations/single_precision/agent.py "$HERE/review-single/old/S0_v19.py"
git_show 497a90f0:implementations/single_precision/alternate.py "$HERE/review-single/old/S1_v17.py"
echo "restored 7 earlier agent copies under $HERE"
