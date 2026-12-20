#!/usr/bin/env bash
# From private/oro at the decision commit, with the original peers and local archives available.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v74-plan
E=$A/v75-build
I=$A/v76-plan
H=$(mktemp -d)
echo "Offline v76 trials in $H"
python3 -IB "$E/verify-Codex.py" --frozen
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$H/review"
(cd "$H/review/problem_pack" && python3 -IB test_simstore.py >"$H/store.log" 2>&1)
grep -Fq 'solved 23 of 23' "$H/store.log"
python3 -IB "$I/trials-Codex.py" "$H" v75 layout n b u g f nf j k
for pair in checked/scopedreply final/adjacent priced/pricedrule;do
    folder=$H/${pair%/*}
    python3 -IB "$I/trials-Codex.py" "$folder" v73 "${pair#*/}"
    python3 -IB "$D/prepare-Codex.py" "$folder"
done
xz -dc "$E/scope-Codex.json.xz" > "$H/scope-v75.json"
bash "$I/panels-Codex.sh" "$H"
python3 -IB "$I/boundaries-Codex.py" "$H" v75 n u b
python3 -IB "$I/contact-Codex.py" "$H" v75 n u b
bash "$I/adjacent-Codex.sh" "$H"
python3 -IB "$I/routes-Codex.py" "$H" v75 j
python3 -IB "$I/transfer-Codex.py" "$H" v75 j k
bash "$I/priced-Codex.sh" "$H"
python3 -IB "$I/facts-Codex.py" "$H" v75 k
python3 -IB "$I/verify-Codex.py" "$H" --short > "$H/panels.json"
cmp "$H/outcomes.json.xz" "$I/outcomes-Codex.json.xz"
if [[ ${1:-} == panels ]];then exit;fi
for pair in checked/scopedreply final/adjacent priced/pricedrule;do
    bash "$I/regress-Codex.sh" "$H/${pair%/*}" "${pair#*/}"
done
python3 -IB "$I/verify-Codex.py" "$H" > "$H/audit.json"
python3 -IB - "$H/audit.json" "$I/audit-Codex.json" <<'PYTHON'
import json,sys
actual,expected=[json.load(open(name)) for name in sys.argv[1:]]
# Peer counts grew during the study. A later superset must also clear the comparison.
for name in expected['retained']:
    assert actual['retained'][name].pop('compared')>=expected['retained'][name].pop('compared')
assert actual==expected
PYTHON
