#!/bin/sh
# Recreate the three submitted primary v19 files (agents free, win, mind) that
# the live-shaped probes compare with the current files. They are not committed
# because Git already holds their exact bytes at 45208916. Run from anywhere.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../.." && pwd)
mkdir -p "$HERE/submitted"
for f in 01_single_precision 02_multi_optimizer 03_mixed_adaptive; do
  git -C "$REPO" -c safe.directory="$REPO" show "45208916:miners/$f/agent.py" > "$HERE/submitted/$f.agent.py"
done
( cd "$HERE/submitted" && sha256sum *.agent.py )
echo "expected: 05d0da80be7d... single, b84e1d7dc3e2... multi, d8087fdaff96... mixed"
