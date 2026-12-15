#!/bin/bash
# Every offline check on the v7 candidate forks/fork_3/agent.py, outputs to analysis/v7-build/out: the v6 suite
# (run_offline_v7.sh), the X1 checks (Wesley's x1_probe and c0_direct with the candidate added), playback on v4's, v5's
# and v6's recordings, the race check, the --all-public build gate, originality and team code.
# C0 on labels uses the candidate's own per-listing test (checks/c0_on_labels_v7.py); the checkout-refusal fixtures run on
# v6 and the candidate (probes/refusal_fixtures_v7.py).
# usage (from private/oro): bash forks/fork_3/analysis/v7-build/run_all_v7.sh
set -u
B=forks/fork_3/analysis/v7-build; O=$B/out; W=notes/review-fork3-v6-wesley-2026-12-15
SHA=$(sha256sum forks/fork_3/agent.py | cut -d' ' -f1)
SRC=winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py
L=/work/_tensor/oro/local-runs/anthony-2026-12-15
bash $B/run_offline_v7.sh
sed "s#AGENTS = (('v5', 'forks/fork_3/agent_v5.py'), ('v6', 'forks/fork_3/agent_v6.py'))#AGENTS = (('v5', 'forks/fork_3/agent_v5.py'), ('v6', 'forks/fork_3/agent_v6.py'), ('candidate', 'forks/fork_3/agent.py'))#" $W/scripts/x1_probe.py > $B/probes/x1_probe-on-v7.py
grep -q "('candidate', 'forks/fork_3/agent.py')" $B/probes/x1_probe-on-v7.py || echo "x1_probe copy: AGENTS line not found"
timeout 900 python3 -I -B $B/probes/x1_probe-on-v7.py > $O/x1_probe.out 2>&1; echo "x1 probe rc=$?"
python3 -I -B $B/probes/make_v6review_probes_v7.py > /dev/null; mkdir -p $O/probes6
for n in cart cart-pending cart-budget approval approval-retry approval-exclusions; do timeout 1800 python3 -I -B $B/probes/$n-v6review-on-v7.py > $O/probes6/$n.txt 2> $O/probes6/$n.err; echo "kevin v6-review $n rc=$?"; done
python3 -I -B $B/checks/b_fixtures_check.py > $O/b_fixtures_check.out 2>&1; echo "B fixtures rc=$?"
timeout 1800 python3 -I -B $B/checks/c0_on_labels_v7.py forks/fork_3/agent.py $L/f3v6-j5 > $O/c0_on_labels.out 2>&1; echo "c0 on labels rc=$?"
timeout 1800 python3 -I -B $B/probes/refusal_fixtures_v7.py forks/fork_3/agent_v6.py forks/fork_3/agent.py > $O/refusal_fixtures.out 2>&1; echo "refusal fixtures rc=$?"
timeout 600 python3 -I -B $W/scripts/c0_direct.py forks/fork_3/agent.py > $O/c0_direct.out 2>&1; echo "c0_direct rc=$?"
PYTHONHASHSEED=0 timeout 5400 python3 -s -P -B $B/playback/playback_v7.py $SHA v5=$L/f3v5 v4=$L/f3v4 v6=$L/f3v6-j5 > $O/playback_v7.txt 2> $O/playback_v7.err; echo "playback rc=$?"
(cd /work/_tensor/oro && timeout 3000 python3 -I -B private/oro/$B/race_check/receipt_race_check.py private/oro/forks/fork_3/agent.py private/oro/forks/fork_3/agent_v5.py > private/oro/$O/receipt_race_check.out 2> private/oro/$O/receipt_race_check.err); echo "race check rc=$?"
timeout 2400 python3 -I forks/fork_1/build_fork.py --line fork_3 --all-public --json forks/fork_3/dist/gate-v7-build.json > $O/gate_v7_build.out 2>&1; echo "gate rc=$?"
timeout 1200 python3 -I forks/fork_2/analysis/tools/source_similarity.py $SRC v7=forks/fork_3/agent.py > $O/source_similarity_v7.out 2>&1; echo "similarity rc=$?"
timeout 1200 python3 -I -B forks/fork_3/analysis/v0-build/team_overlap_public.py forks/fork_3/agent.py > $O/team_overlap_v7.out 2>&1; echo "overlap rc=$?"
timeout 1200 python3 -I -B forks/fork_3/analysis/v4-build/team_overlap_extra.py forks/fork_3/agent.py forks/fork_2/agent.py >> $O/team_overlap_v7.out 2>&1; echo "extra rc=$?"
echo "all done for $SHA"
