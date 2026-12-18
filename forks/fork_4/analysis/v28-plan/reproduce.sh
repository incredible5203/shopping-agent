#!/usr/bin/env bash
# Run only in a disposable copy of the private repository at the planning commit.
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v28-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
lab=/tmp/oro-f4-v1/v28-plan
mkdir -p "$z/out" "$lab"
store_observation() {
  local name=$1 script=$2
  shift 2
  python3 -IB "$z/$script.py" "$@" > "$lab/$name.json"
  cp "$lab/$name.json" "$z/out/$name.json"
}
python3 -IB "$z/candidate28.py" base VPYFR VXFR
for arm in VPYFR VXFR
do
  tag=check
  suffix=
  if [ "$arm" = VXFR ]; then tag=final; suffix=-final; fi
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls28.py" "$arm" static > "$z/out/originality$suffix.json"
  python3 -IB "$z/controls28.py" "$arm" scan "$recordings"
  cp "$lab/$arm-scan.json" "$z/out/gate$suffix.json"
  for op in panels matrix interactions decisions trace
  do
    python3 -IB "$z/controls28.py" "$arm" "$op" "$recordings"
    cp "$lab/$arm/source/source/$op.json" "$z/out/$tag-$op.json"
  done
  store_observation "$tag-history" controls28 "$arm" history "$recordings"
done
store_observation build-payments study28 build-payments P X Y PX PY VPYFR
store_observation extra-receipts study28 extra-receipts P X Y PY VPYFR
store_observation build-grants study28 build-grants V W VE VPYFR
store_observation build-duties study28 build-duties V E VE VEK VPYFR
store_observation orders study28 orders V W VPYFR
store_observation context study28 context V W VPYFR
store_observation groups study28 groups R D VPYFR
store_observation fibers study28 fibers F VPYFR
store_observation fabrics study28 fabrics F VPYFR
store_observation approvals study28 approvals V VPYFR
store_observation events study28 events V VPYFR
store_observation new-authority study28 new-authority V W VPYFR
store_observation new-end study28 new-end E VE VEK VPYFR
store_observation new-settle study28 new-settle P Y VPYFR
store_observation new-fabric study28 new-fabric F VPYFR
store_observation challenge challenge28
store_observation contract contract28 cart P X Y VPYFR VFR
for place in opening answer cart
do
  store_observation "contract-$place" contract28 "$place" P X Y VPYFR VXFR
done
store_observation check-anatomy anatomy28
store_observation check-prefix prefix28 "$recordings"
store_observation denial denial28
store_observation cross cross28
store_observation accepted groups28
store_observation carts cart28
for op in earlier events paths coverage preserve scope post empty
do
  store_observation "check-$op" original28 "$op" "$recordings"
done
store_observation panels matrix28 "$recordings" 5
for op in prefix earlier events anatomy paths coverage accepted carts post empty scope preserve challenge \
          build-grants denial cross build-payments extra-receipts new-settle receipts physical-payments \
          new-authority new-end new-fabric groups fibers orders context approvals fabrics build-duties
do
  store_observation "final-$op" final28 "$op" "$recordings"
done
store_observation final-panels85 repeat28 "$recordings" 5
python3 -IB "$z/controls28.py" VXFR limits "$recordings"
cp "$lab/VXFR/source/source/limits.json" "$z/out/final-limits.json"
store_observation final-timing final28 timing "$recordings"
store_observation verified verify
