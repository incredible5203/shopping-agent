#!/bin/sh
# Recreate the earlier agent copies that some r12 probes compare against.
# They are not committed because Git already holds their exact bytes.
# Run from anywhere; delete the restored files afterwards if you like.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../.." && pwd)
git_show() { git -C "$REPO" -c safe.directory="$REPO" show "$1" > "$2"; }
mkdir -p "$HERE/review-mixed/old" "$HERE/review-multi/fork_a/old" "$HERE/review-multi/own/old"
git_show 7a65782:implementations/mixed_adaptive/agent.py      "$HERE/review-mixed/old/x0_v14.py"
git_show 7a65782:implementations/mixed_adaptive/alternate.py  "$HERE/review-mixed/old/x1_v12.py"
git_show 03a58df:implementations/mixed_adaptive/alternate.py  "$HERE/review-mixed/old/x1_v13_03a.py"
git_show 03a58df:implementations/mixed_adaptive/alternate.py  "$HERE/review-mixed/old/x1_v13_pre492.py"
git_show 7a65782:implementations/single_precision/agent.py     "$HERE/review-single/probes/old_S0.py"
git_show 7a65782:implementations/single_precision/alternate.py "$HERE/review-single/probes/old_S1.py"
git_show 7a65782:implementations/multi_optimizer/agent.py      "$HERE/review-multi/fork_a/old/agent.py"
git_show 7a65782:implementations/multi_optimizer/alternate.py  "$HERE/review-multi/fork_a/old/agent_v1.py"
git_show 7a65782:implementations/multi_optimizer/agent.py      "$HERE/review-multi/own/old/agent_v14.py"
git_show 7a65782:implementations/multi_optimizer/alternate.py  "$HERE/review-multi/own/old/agent_v1_v12.py"
echo "restored 10 earlier agent copies under $HERE"
