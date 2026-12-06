#!/bin/sh
# Recreate the earlier/submitted agent copies that some r16 probes compare against.
# They are not committed because Git already holds their exact bytes.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../.." && pwd)
git_show() { mkdir -p "$(dirname "$2")"; git -C "$REPO" -c safe.directory="$REPO" show "$1" > "$2"; }
git_show 4520891:implementations/mixed_adaptive/agent.py "$HERE/forensics/submitted/mixed_adaptive.py"
git_show 4520891:implementations/multi_optimizer/agent.py "$HERE/forensics/submitted/multi_optimizer.py"
git_show 4520891:implementations/single_precision/agent.py "$HERE/forensics/submitted/single_precision.py"
git_show 497a90f0:implementations/single_precision/agent.py "$HERE/forensics/today/01_single_precision.py"
git_show 497a90f0:implementations/multi_optimizer/agent.py "$HERE/forensics/today/02_multi_optimizer.py"
git_show 497a90f0:implementations/mixed_adaptive/agent.py "$HERE/forensics/today/03_mixed_adaptive.py"
git_show 5963aa9:implementations/single_precision/agent.py "$HERE/rerun/r15single_patched/old/S0_v17.py"
git_show 5963aa9:implementations/single_precision/alternate.py "$HERE/rerun/r15single_patched/old/S1_v15.py"
git_show 62b7640:implementations/mixed_adaptive/agent.py "$HERE/review-mixed/fresh/old/x0_v18.py"
git_show 62b7640:implementations/mixed_adaptive/alternate.py "$HERE/review-mixed/fresh/old/x1_v16.py"
git_show 4520891:implementations/mixed_adaptive/agent.py "$HERE/review-mixed/live/x0_submitted_4520891.py"
git_show 4520891:implementations/multi_optimizer/agent.py "$HERE/review-multi/live/submitted/agent.py"
git_show 62b7640:implementations/multi_optimizer/agent.py "$HERE/review-multi/live/submitted/agent_62b.py"
git_show 4520891:implementations/multi_optimizer/alternate.py "$HERE/review-multi/live/submitted/agent_v1.py"
git_show 62b7640:implementations/multi_optimizer/alternate.py "$HERE/review-multi/live/submitted/agent_v1_62b.py"
git_show 4520891:implementations/single_precision/agent.py "$HERE/review-single/old/S0_sub.py"
git_show 62b7640:implementations/single_precision/agent.py "$HERE/review-single/old/S0_v18.py"
git_show 4520891:implementations/single_precision/alternate.py "$HERE/review-single/old/S1_sub.py"
git_show 62b7640:implementations/single_precision/alternate.py "$HERE/review-single/old/S1_v16.py"
echo "restored 19 earlier agent copies under $HERE"
