#!/bin/bash
# Run from private/oro. Existing fork checks write only the candidate and the named reports.
set -euo pipefail
F=forks/fork_3
E=$F/analysis/v8-repair
OUT=$E/out
mkdir -p "$OUT"
scratch=$(mktemp -d)
python3 -I -B "$E/build.py" "$scratch/built.py" | tee "$scratch/build.txt"
hash=$(sha256sum "$scratch/built.py" | cut -d' ' -f1)
test "$hash" = "$1"
for path in "$F/agent.py" "$F/dist/agent.py"; do
    prior=$(sha256sum "$path" | cut -d' ' -f1)
    test "$prior" = "$hash" || test "$prior" = cc3100c7cd4e4393e7984b54f45c1dce384341bbe2b554586a1c3bc258c05ef8
done
cp "$scratch/build.txt" "$OUT/build.txt"
cp "$scratch/built.py" "$F/agent.py"
SOURCE=winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py
python3 -I -B forks/fork_1/build_fork.py --line fork_3 --all-public --json "$OUT/gate.json" > "$scratch/gate.txt" &
gate=$!
python3 -I -B forks/fork_2/analysis/tools/source_similarity.py "$SOURCE" v8="$F/agent.py" > "$OUT/source.txt" &
source_check=$!
python3 -I -B "$F/analysis/v0-build/team_overlap_public.py" "$F/agent.py" > "$OUT/inheritance.txt" &
public=$!
python3 -I -B "$F/analysis/v4-build/team_overlap_extra.py" "$F/agent.py" forks/fork_1/agent.py forks/fork_2/agent.py forks/fork_2/analysis/v20-prep/e-trial/v19e.py > "$OUT/extras.txt" &
others=$!
python3 -I -B forks/fork_1/analysis/tools/team_check.py --artifact "$F/agent.py" --json "$OUT/team.json" > "$scratch/team.txt" || test -s "$OUT/team.json"
for job in "$gate" "$source_check" "$public" "$others"; do wait "$job"; done
cmp "$F/agent.py" "$F/dist/agent.py"
grep 'binding check.*PASS' "$OUT"/{inheritance,extras}.txt
python3 -I -B - "$hash" <<'PY'
import json, sys
from pathlib import Path
p = Path('forks/fork_3')
g = json.loads((p/'analysis/v8-repair/out/gate.json').read_text())
assert g['ok'] and g['artifact_sha256'] == sys.argv[1]
print('Build checks', g['ok'], g['artifact_bytes'], g['artifact_sha256'])
PY
