#!/bin/bash
# Every offline check of the v6 plan on the candidate forks/fork_3/agent.py, in one chain, for the freeze checklist:
# run_offline_v6.sh, playback, the race check, the C arm, the --all-public build gate, originality and team code.
# usage (from private/oro): bash forks/fork_3/analysis/v6-build/run_all_v6.sh
set -u
B=forks/fork_3/analysis/v6-build; O=$B/out
SHA=$(sha256sum forks/fork_3/agent.py | cut -d' ' -f1)
SRC=winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py
bash $B/run_offline_v6.sh
PYTHONHASHSEED=0 timeout 5400 python3 -s -P -B $B/playback/playback_v6.py $SHA v5=/work/_tensor/oro/local-runs/anthony-2026-12-15/f3v5 v4=/work/_tensor/oro/local-runs/anthony-2026-12-15/f3v4 > $O/playback_v6.txt 2> $O/playback_v6.err; echo "playback rc=$?"
(cd /work/_tensor/oro && timeout 3000 python3 -I -B private/oro/$B/race_check/receipt_race_check.py private/oro/forks/fork_3/agent.py private/oro/forks/fork_3/agent_v5.py > private/oro/$O/receipt_race_check.out 2> private/oro/$O/receipt_race_check.err); echo "race check rc=$?"
python3 -I -B $B/make_v6c.py $SHA > $O/make_v6c.out 2>&1; echo "v6c rc=$?"
timeout 2400 python3 -I forks/fork_1/build_fork.py --line fork_3 --all-public --json forks/fork_3/dist/gate-v6-build.json > $O/gate_v6_build.out 2>&1; echo "gate rc=$?"
timeout 1200 python3 -I forks/fork_2/analysis/tools/source_similarity.py $SRC v6=forks/fork_3/agent.py > $O/source_similarity_v6.out 2>&1; echo "similarity rc=$?"
timeout 1200 python3 -I -B forks/fork_3/analysis/v0-build/team_overlap_public.py forks/fork_3/agent.py > $O/team_overlap_v6.out 2>&1; echo "overlap rc=$?"
timeout 1200 python3 -I -B forks/fork_3/analysis/v4-build/team_overlap_extra.py forks/fork_3/agent.py forks/fork_2/agent.py >> $O/team_overlap_v6.out 2>&1; echo "extra rc=$?"
echo "all done for $SHA"
