#!/bin/bash
# Reproduce single/v6/r11_s1_heldout_replies.v6.out: the round-11 corpus on the round-10 single agents (06c1461).
# Run from anywhere inside the repository checkout; needs git and the repository's dev dependencies.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(git -C "$HERE" rev-parse --show-toplevel)
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
cp "$HERE"/../*.py "$WORK"/; cp "$HERE"/base7.py "$WORK"/base7.py; mkdir "$WORK"/miner
git -C "$ROOT" -c safe.directory="$ROOT" show 06c1461:miners/01_single_precision/agent.py > "$WORK"/miner/agent.py
git -C "$ROOT" -c safe.directory="$ROOT" show 06c1461:miners/01_single_precision/agent_v1.py > "$WORK"/miner/agent_v1.py
export PYTHONPATH="$ROOT/notes/review-evidence/wesley-probes/round11-bc55fe9${PYTHONPATH:+:$PYTHONPATH}"
cd /tmp && PYTHONDONTWRITEBYTECODE=1 ORO_PRIVATE_ROOT="$ROOT" python3 "$WORK"/r11_s1_heldout_replies.py
