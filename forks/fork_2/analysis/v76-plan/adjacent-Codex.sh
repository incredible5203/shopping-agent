#!/usr/bin/env bash
set -euo pipefail
A=forks/fork_2/analysis
E=$A/v75-build
M=$A/v75-plan
I=$A/v76-plan
H=$1
bash "$M/selected-Codex.sh" "$H" j >"$H/j.log" 2>&1 & ready=$!
python3 -IB "$E/scope-Codex.py" "$H" j
python3 -IB "$I/boundaries-Codex.py" "$H" j
python3 -IB "$I/contact-Codex.py" "$H" j
python3 -IB "$M/late-Codex.py" "$H" j > "$H/late-j.log"
python3 -IB "$E/events-Codex.py" "$H/arms/j.py" > "$H/events-j.json"
python3 -IB "$M/branch-Codex.py" "$H" v75 j > "$H/branch-j.json"
wait "$ready"
