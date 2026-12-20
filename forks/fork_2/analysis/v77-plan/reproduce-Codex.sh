#!/usr/bin/env bash
# Run in private/oro with the original peers and local archives at this decision commit.
set -euo pipefail
P=forks/fork_2/analysis/v77-plan
q=$(mktemp -d)
echo "v77 offline experiments in $q"
bash "$P/prepare-Codex.sh" "$q"
bash "$P/screen-Codex.sh" "$q"
python3 -IB "$P/edits-Codex.py" "$q" v76 bounded answered
python3 -IB "$P/revisions-Codex.py" "$q" v76 fact property bounded answered
python3 -IB "$P/lifecycle-Codex.py" "$q" v76 answered
python3 -IB "$P/cache-Codex.py" "$q" v76 bounded answered
python3 -IB "$P/refresh-Codex.py" "$q" v76 bounded spaces answered
for arm in bounded answered;do
    bash "$P/selected-Codex.sh" "$q" "$arm"
    if [[ ${1:-} != panels ]];then bash "$P/checks-Codex.sh" "$q" "$arm";fi
done
flags=()
if [[ ${1:-} == panels ]];then flags+=(--panels);fi
python3 -IB "$P/verify-Codex.py" "$q" "${flags[@]}" > "$q/audit.json"
cmp "$q/outcomes-Codex.json.xz" "$P/outcomes-Codex.json.xz"
python3 -IB - "$q/audit.json" "$P/audit-Codex.json" <<'PY'
import sys,json
actual,prior=[json.load(open(name))for name in sys.argv[1:]]
if 'retained'not in actual:prior.pop('retained')
else:
    for label in ('bounded','answered'):
        assert actual['retained'][label].pop('compared')>=prior['retained'][label].pop('compared')
assert actual==prior
print('Verified all requested v77 comparisons.')
PY
