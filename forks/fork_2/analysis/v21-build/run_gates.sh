#!/bin/bash
# The v21 offline gates (plan section 4, items 1 and 2), on forks/fork_2/agent.py as stage f wrote it:
# the build gate, binding check 2, originality against the source, and the whole suite against v20 and v19.
set -u
ROOT=/work/_tensor/oro/private/oro
OUT=$ROOT/forks/fork_2/analysis/v21-build/out
SUITE=/work/_tensor/oro/local-runs/anthony-2026-12-15/suite-all
cd $ROOT
python3 -I -B forks/fork_1/build_fork.py --line fork_2 --all-public --json forks/fork_2/dist/gate-v21.json > $OUT/gate.out 2> $OUT/gate.err
echo "gate exit status $?" > $OUT/gate.status
python3 -I -B forks/fork_3/analysis/v0-build/team_overlap_public.py forks/fork_2/dist/agent.py > $OUT/team_overlap_public.out 2> $OUT/team_overlap_public.err
echo "team_overlap exit status $?" >> $OUT/gate.status
python3 -I -B forks/fork_2/analysis/tools/source_similarity.py \
  winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py \
  v20=forks/fork_2/agent_v20.py v21=forks/fork_2/agent.py > $OUT/source_similarity.out 2>&1
echo "source_similarity exit status $?" >> $OUT/gate.status
bash forks/fork_2/analysis/v20-prep/suite_all.sh v21 forks/fork_2/agent.py $SUITE > $OUT/suite_run.log 2>&1
timeout 1800 python3 -I -B forks/fork_2/checks/v21_cases.py forks/fork_2/agent.py > $SUITE/v21.v21_cases.out 2>&1; echo "exit $?" >> $SUITE/v21.v21_cases.out
for v in v19 v20; do
  [ -f $SUITE/$v.v21_cases.out ] || { timeout 1800 python3 -I -B forks/fork_2/checks/v21_cases.py forks/fork_2/agent_$v.py > $SUITE/$v.v21_cases.out 2>&1; echo "exit $?" >> $SUITE/$v.v21_cases.out; }
done
python3 -I -B forks/fork_2/analysis/v21-instruments/suite_report.py $SUITE v20 forks/fork_2/agent_v20.py v21 forks/fork_2/agent.py > $OUT/suite_report_v20_v21.out 2>&1
python3 -I -B forks/fork_2/analysis/v21-instruments/suite_report.py $SUITE v19 forks/fork_2/agent_v19.py v21 forks/fork_2/agent.py > $OUT/suite_report_v19_v21.out 2>&1
echo "gates done $(date -u +%H:%M)"
