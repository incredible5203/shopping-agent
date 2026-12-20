#!/usr/bin/env bash
# Run in private/oro with Python 3.12. The panels mode needs no prior paid logs.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v78-plan
q=$(mktemp -d)
echo "v78 disposable sources and outcomes in $q"
bash "$J/prepare-Codex.sh" "$q"
bash "$J/run-Codex.sh" "$q"
python3 -IB "$J/pottery-Codex.py" "$q" v77 stop pair chain broad blanket weak last signal final
python3 -IB "$J/slack-Codex.py" "$q" v77 chain last signal final
python3 -IB "$A/v73-plan/bookbinding-Codex.py" "$q" u72 v77 chain signal >"$q/book-probe.json"
for arm in chain signal; do
    bash "$A/v77-plan/selected-Codex.sh" "$q" "$arm"
    bash "$J/extra-Codex.sh" "$q" "$arm"
done
python3 -IB "$J/questions-Codex.py" "$q/review" v77 control a q s aq as qs aqs
python3 -IB "$J/questions-Codex.py" "$q/review" signal control aqs
python3 -IB "$J/budget-Codex.py" "$q" > "$q/budget.json"
cmp "$q/budget.json" "$J/budget-Codex.json"
cmp "$q/questions-Codex.json.xz" "$J/questions-Codex.json.xz"
flags=()
if [[ ${1:-} == panels ]];then flags+=(--panels)
else bash "$J/checks-Codex.sh" "$q" signal
fi
python3 -IB "$J/verify-Codex.py" "$q" "${flags[@]}" >"$q/audit.json"
cmp "$q/outcomes-Codex.json.xz" "$J/outcomes-Codex.json.xz"
python3 -IB - "$q/audit.json" "$J/audit-Codex.json" <<'PY'
import sys,json
actual,prior=[json.load(open(name))for name in sys.argv[1:]]
if 'retained'not in actual:del prior['retained']
assert actual==prior
PY
