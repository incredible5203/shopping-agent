#!/usr/bin/env bash
# From private/oro, with local test archives and the pinned reference inventory.
set -euo pipefail
A=forks/fork_2/analysis
Z=$A/v85-plan
V=$A/v84-plan
q=$(mktemp -d)
j=$q/guard
echo "Trial data in $q"
python3 -IB "$A/v84-build/verify-Codex.py" --frozen
python3 -IB "$Z/trials-Codex.py" "$q" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$q"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$q/review"
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py >"$q/store.log" 2>&1)
mkdir -p "$j"
cp -ar "$q"/{arms,sources.json,review,store.log} "$j/"
compare(){ python3 -IB "$Z/compare-Codex.py" "$q" "$@"; }
compare ribbons,recipient,contracts,terms v84 local s b sb p sp bp sbp r sbpr carry always reuse cost pricedp costr priced
compare dialogue,refusal,journals v84 local p r sbp sbpr reuse cost pricedp costr priced
compare dialogue sb always
compare trace v84 sbpr priced
compare medals,edges,continuation,objects,garden,cancellation,slice,stages,evidence sbp sbpr priced
bash "$V/compare-Codex.sh" "$q" sbpr
bash "$V/compare-Codex.sh" "$j" priced
if [[ ${1:-} = panels ]];then
    python3 -IB "$Z/verify-Codex.py" "$q" --panels >"$q/panels.json"
else
    python3 -IB "$Z/opening-Codex.py" >"$q/opening.json"
    bash "$Z/checks-Codex.sh" "$j" priced
    python3 -IB "$Z/histories-Codex.py" "$j" >"$j/histories.json"
    cmp "$Z/histories-Codex.json" "$j/histories.json"
    cmp "$Z/histories-Codex.json.xz" "$j/histories-Codex.json.xz"
    python3 -IB "$Z/verify-Codex.py" "$q" >"$q/audit.json"
    cmp "$Z/audit-Codex.json" "$q/audit.json"
fi
for k in outcomes paths;do cmp "$Z/$k-Codex.json.xz" "$q/$k-Codex.json.xz";done
