#!/bin/bash
# Regenerates every output used in the R17 reserve verification (serial, nice'd).
# Snapshots: control = git archive 4519e72f implementations; current = working-tree copies
# listed in outputs/current-snapshot-manifest.txt. Nothing in the repository is written.
set -u
B=/tmp/claude-1000/s/299790369037/scratchpad/r17-reserve
cd "$B"
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
run() { out=$1; shift; timeout 900 nice python3 "$@" > "outputs/$out.jsonl" 2> "outputs/$out.stderr"; }

# Item 1 (S1), R16 live world t-0040fbe66b, page size 2
run s1_r16_control_p2_sweep        scripts/s1_repro.py $B/control control page=2 13 12 11 10 9 8
run s1_r16_control_gated_p2_sweep  scripts/s1_repro.py $B/control control_gated page=2 gate=reserve 60 13 12 11 10 9 8
run s1_r16_current_p2_sweep        scripts/s1_repro.py $B/current current page=2 60 13 12 11 10 9 8
run s1_noacc_control               scripts/s1_repro.py $B/control control page=2 catalog=noacc 60 11 10 9 8
run s1_noacc_control_gated         scripts/s1_repro.py $B/control control_gated page=2 catalog=noacc gate=reserve 60 11 10 9 8
run s1_noacc_current               scripts/s1_repro.py $B/current current page=2 catalog=noacc 60 11 10 9 8
run s1_r16_control_local_p2        scripts/s1_repro.py $B/control control_local page=2 global=false 60 12 10 8 6
run s1_r16_control_local_gated_p2  scripts/s1_repro.py $B/control control_local_gated page=2 global=false gate=reserve 60 12 10 8 6

# Item 2 (M1 refine)
run m1_refine_control_sweep      scripts/m1_refine_repro.py $B/control control 11 10 9 8
run m1_refine_control_off_sweep  scripts/m1_refine_repro.py $B/control control_refine_off refine=off 11 10 9 8
run m1_refine_current_sweep      scripts/m1_refine_repro.py $B/current current 30 11 10 9 8

# Item 3 (M1) and extra E1 (M0): reply-role failure at the first approval
for s in control current; do
  run m1_reply_$s scripts/reply_failure_repro.py $B/$s $s alternate.py none malformed1 malformed2 outage1 outage2
  run m0_reply_$s scripts/reply_failure_repro.py $B/$s $s agent.py none malformed2 outage2
done

# Item 4 (M0): (a) ordered-proof acquisition; (b) finish counts and the optional next page
for s in control current; do
  for w in ordered single; do run m0_${w}_${s}_sweep scripts/m0_repro.py $B/$s $s $w 30 11 10 9 8; done
  for w in basket basket_x; do run m0_${w}_${s}_30 scripts/m0_repro.py $B/$s $s $w 30; done
  for p in paged single_page; do
    run m0_page_${s}_2_${p} scripts/m0_page_repro.py $B/$s $s 2 $p 11 10 9 8
    run m0_page_${s}_1_${p} scripts/m0_page_repro.py $B/$s $s 1 $p 7 6 5
    run m1_page_${s}_2_${p} scripts/m0_page_repro.py $B/$s ${s}_M1 2 $p engine=alternate.py 30 11 10 9   # extra E2
  done
done

# Candidate acceptance file against each snapshot
for s in control current; do
  R17_RESERVE_ENGINE_ROOT=$B/$s timeout 1500 nice python3 -m pytest -p no:cacheprovider -q -rA \
    test_six_candidate_r17_reserve_requests.py > outputs/pytest_candidate_on_$s.txt 2>&1
done
