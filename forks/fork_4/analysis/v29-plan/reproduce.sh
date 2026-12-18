#!/usr/bin/env bash
# Run from private/oro with the original recordings mounted.
set -euo pipefail
L=forks/fork_4/analysis
P29=$L/v29-plan
O29=$P29/out
X29=/tmp/oro-f4-v1/v29-plan
paid=${1:-../../local-runs/fork4-v2-2026-12-17/paid}
test -d "$paid"
mkdir -p "$X29" "$O29"
export L P29 O29 X29 paid
python3 -IB "$P29/candidate29.py" base K KVFRCAQ
run_probe() {
    local driver=$1 destination=$2
    shift 2
    python3 -IB "$P29/$driver.py" "$@" > "$X29/$destination.json"
    cp "$X29/$destination.json" "$O29/$destination.json"
    echo "$destination saved"
}
run_probe layout29 layout
run_batches() {
    local prefix=$1
    xargs -P 3 -d '\n' -n 1 bash -ec '
        read -ra job <<< "$2"
        run_probe study29 "$1${job[0]}" "${job[@]}"
    ' _ "$prefix"
}
export -f run_probe
run_batches "" <<'PILOTS'
joint K R C A KRCA D U KVFXRCA
cross R C A KRCA D U KVFXRCA
payment K X Y KVFXRCA
new-end E H KHB KVFXRCAHB
approval K V W KVFXRCA
fabric K F KVFXRCA
new-authority V W KVFXRCA
checkout V X KVFXRCA
new-settle X Y KVFXRCA
new-fabric F KVFXRCA
build-duties E H KHB KVFXRCAHB
groups R D KVFXRCA
fresh-confirmation A C R KRCA U KVFXRCA
fresh-ending E H KHB KVFXRCAHB
fresh-settlement X Y KVFXRCAQ
fresh-fibers F KVFXRCAQ
fresh-statements V W KVFXRCAQ
PILOTS
run_batches q- <<'SAFE'
fresh-confirmation KCQ KAQ KVFXRCAQ
joint KCQ KAQ KVFXRCAQ
cross KCQ KAQ KVFXRCAQ
SAFE
run_batches chosen- <<'FINAL'
joint KVFRCAQ
cross KVFRCAQ
payment KVFRCAQ
new-end KVFRCAQ
approval KVFRCAQ
fabric KVFRCAQ
new-authority KVFRCAQ
checkout KVFRCAQ
new-settle KVFRCAQ
new-fabric KVFRCAQ
build-duties KVFRCAQ
groups KVFRCAQ
fresh-confirmation KVFRCAQ
fresh-ending KVFRCAQ
fresh-settlement KVFRCAQ
fresh-fibers KVFRCAQ
fresh-statements KVFRCAQ
FINAL
run_probe chain29 chain
run_probe denial29 denial
run_probe recovery29 recovery
python3 -IB "$P29/matrix29.py" "$paid" 6 > "$X29/matrix85.json" 2> "$X29/matrix85.log" || { tail -18 "$X29/matrix85.log"; exit 1; }; cp "$X29/matrix85.json" "$O29/matrix85.json"; wc -l "$X29/matrix85.log"
printf '%s\n' prefix paths coverage accepted carts anatomy earlier events preserve challenge empty post scope contract-opening contract-answer contract-cart | xargs -P 3 -n 1 bash -ec '
    run_probe retained29 "$1" "$1" "$paid"
' _
printf '%s\n' static history panels matrix interactions decisions trace | xargs -P 3 -n1 bash -c '
 set -eo pipefail
 arm=KVFRCAQ
 op=$1
 if [ "$op" = static ]; then
   python3 -IB "$L/v1-build/originality.py" "$X29/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$P29/controls29.py" "$arm" static > "$X29/$op.json"
 elif [ "$op" = history ]; then
   python3 -IB "$P29/controls29.py" "$arm" "$op" "$paid" > "$X29/$op.json"
 else
   python3 -IB "$P29/controls29.py" "$arm" "$op" "$paid" > "$X29/$op.log" 2>&1 || { tail -12 "$X29/$op.log"; exit 1; }
   cp "$X29/$arm/source/source/$op.json" "$X29/$op.json"
 fi
 cp "$X29/$op.json" "$O29/$op.json"
 echo "$op passed"
' _
python3 -IB "$P29/controls29.py" KVFRCAQ scan "$paid"
cp "$X29/KVFRCAQ-scan.json" "$O29/gate.json"
python3 -IB "$P29/controls29.py" KVFRCAQ limits "$paid"
cp "$X29/KVFRCAQ/source/source/limits.json" "$O29/limits.json"
run_probe retained29 timing timing "$paid"
run_probe verify verified
