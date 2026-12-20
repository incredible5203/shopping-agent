#!/usr/bin/env bash
# Run in private/oro using Python 3.12. Supply panels to omit legacy paid archives.
set -euo pipefail
J=forks/fork_2/analysis/v79-plan
q=$(mktemp -d)
echo "Disposable v79 experiments in $q"
bash "$J/prepare-Codex.sh" "$q"
bash "$J/screen-Codex.sh" "$q"
for study in awards continuity; do
    python3 -IB "$J/$study-Codex.py" "$q" v78 nrac nr ac sticky anyterm
done
python3 -IB "$J/timing-Codex.py" "$q" >"$q/timing.json"
cmp "$q/timing.json" "$J/timing-Codex.json"
bash "$J/selected-Codex.sh" "$q" nrac
python3 -IB "$J/repeats-Codex.py" "$q/review" >"$q/repeats.json"
python3 -IB "$J/read-test-Codex.py" "$q/review" >"$q/read-test.json"
bash "$J/questions-Codex.sh" "$q" broad narrow paired
bash "$J/questions-Codex.sh" "$q" single last joined jointlast
python3 -IB "$J/disclosures-Codex.py" "$q/review" >"$q/disclosures.json"
flags=()
if [[ ${1:-} == panels ]];then flags+=(--panels)
else bash "$J/checks-Codex.sh" "$q" nrac
fi
python3 -IB "$J/verify-Codex.py" "$q" "${flags[@]}" >"$q/audit.json"
cmp "$q/mixed-Codex.json.xz" "$J/mixed-Codex.json.xz"
cmp "$q/outcomes-Codex.json.xz" "$J/outcomes-Codex.json.xz"
python3 -IB - "$q/audit.json" "$J/audit-Codex.json" <<'PY'
import sys,json
actual,prior=[json.load(open(name))for name in sys.argv[1:]]
if 'retained'not in actual:del prior['retained']
assert actual==prior
PY
