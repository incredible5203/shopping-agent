#!/bin/bash
# Run from private/oro after build_checks.sh. Every replay uses recorded responses.
set -euo pipefail
F=forks/fork_3
OLD=$F/analysis/v8-build
N=$F/analysis/v8-repair
C=$F/agent.py
H=65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2
PAID=cc3100c7cd4e4393e7984b54f45c1dce384341bbe2b554586a1c3bc258c05ef8
NEUTRAL=f5cf5afae3120e382ab0368ac7d4bb7c5ce2d263b040c01275a2c7d8830bf90d
P=(python3 -I -B)
W=$(mktemp -d "$1/accept-XXXXXXXX")
echo "$W"
cmp "$C" "$F/dist/agent.py"
test "$(sha256sum "$C" | cut -d' ' -f1)" = "$H"
"${P[@]}" - "$N/out" "$H" <<'PY'
import json, sys
from pathlib import Path
out = Path(sys.argv[1])
g = json.loads((out / 'gate.json').read_bytes())
assert g['ok'] and g['artifact_sha256'] == sys.argv[2] and g['artifact_bytes'] < 900000
for name in ['inheritance.txt', 'extras.txt']:
    assert (out / name).read_text().strip().endswith('PASS')
PY

git show 24dbb11bd6dc8a48a3a9aee8c2e3c2d0e3d0e31d:"$C" > "$W/base.py"
"${P[@]}" "$N/build.py" "$W/neutral.py" --factor-only
"${P[@]}" "$OLD/regression.py" "$W/neutral.py" "$NEUTRAL" --only replay --jobs 4 > "$W/neutral.log" 2>&1 &
neutral=$!
"${P[@]}" "$OLD/regression.py" "$C" "$H" --only replay --jobs 5 > "$W/replay.log" 2>&1 &
replay=$!
"${P[@]}" "$OLD/regression.py" "$C" "$H" --only suite --jobs 5 > "$W/suite.log" 2>&1 &
suite=$!
"${P[@]}" "$OLD/regression_trace.py" "$C" "$H" > "$W/trace.log" 2>&1 &
trace=$!
"${P[@]}" "$N/check.py" "$W/base.py" "$PAID" "$W/baseline.json" > "$W/baseline.log" || test "$?" = 1
"${P[@]}" "$N/check.py" "$C" "$H" "$W/check.json" > "$W/check.log"
"${P[@]}" "$OLD/checkout.py" --candidate "$C" --sha256 "$H" --json "$W/original.json" > "$W/original.log"
"${P[@]}" "$OLD/checkout_review.py" --candidate "$C" --sha256 "$H" --json "$W/supplement.json" > "$W/supplement.log"
"${P[@]}" "$N/replay_kl.py" "$C" "$H" "$W/kl_replay.json" > "$W/kl_replay.log"
for job in "$neutral" "$replay" "$suite" "$trace"; do wait "$job"; done
"${P[@]}" "$N/collect.py" "$W" "$W/neutral.log"
