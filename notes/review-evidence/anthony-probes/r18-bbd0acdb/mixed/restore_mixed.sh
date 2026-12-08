#!/bin/sh
# Recreate the X1 v19 control (Git b393eeb4) that a1_replay.py compares with the
# delivered X1 v20. Git holds the exact bytes, so it is not committed.
set -eu
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0='*'
HERE=$(cd "$(dirname "$0")" && pwd); O=$(cd "$HERE/../../../../.." && pwd)
mkdir -p "$HERE/staged"
git -C "$O" show b393eeb4:miners/03_mixed_adaptive/agent_v1.py > "$HERE/staged/X1-b393eeb4.py"
sha256sum "$HERE/staged/X1-b393eeb4.py"; echo "expected: 9ef022ce1bed..."
