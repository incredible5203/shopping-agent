#!/bin/sh
# Recreate the earlier agent bytes some round-17 probes compare against:
#   - the submitted v19 primaries (via the round-16 restore script), used by
#     mixed/common.py and multi/p1_partA.py through ../r16-497a90f0/submitted/;
#   - the round-16-reviewed SINGLE files (delivery 497a90f0), used by
#     single/hlib.py when run with HLIB_OLD=1.
# They are not committed because Git already holds their exact bytes.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../.." && pwd)
sh "$HERE/../r16-497a90f0/restore_submitted.sh"
mkdir -p "$HERE/single/old"
git -C "$REPO" -c safe.directory="$REPO" show 497a90f0:miners/01_single_precision/agent.py > "$HERE/single/old/agent_v19.py"
git -C "$REPO" -c safe.directory="$REPO" show 497a90f0:miners/01_single_precision/agent_v1.py > "$HERE/single/old/agent_v1_v17.py"
( cd "$HERE/single/old" && sha256sum *.py )
echo "expected: 13ac3680eda8... agent_v19.py, 1bd6938830b7... agent_v1_v17.py"
