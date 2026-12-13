#!/bin/bash
# The E2 replay inputs for race 52 (raw2), built in scratch from scratch copies of the replay scripts (python3 -I -B),
# then field_silent.py (post-repair and pre-repair) with v13 and v16, and field_own.py (post- and pre-repair) with v12.
S=/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge
R=$S/mirror_new/forks/fork_2/analysis/e2-judge/replay
RO=$S/mirror_old/forks/fork_2/analysis/e2-judge/replay
F=/work/_tensor/oro/private/oro/forks/fork_2
W=$S/work52; mkdir -p $W; cd $W
set -e
python3 -I -B $R/load.py 52 /work/_tensor/oro/harvest/race52-2026-12-13/raw2
python3 -I -B $R/replies.py 52
python3 -I -B $R/vocab.py 52
python3 -I -B $R/reveals_run2.py 52
python3 -I -B $R/searches.py 52
python3 -I -B $R/needs.py 52
set +e
python3 -I -B $S/mirror_new/forks/fork_2/analysis/v14-candidates/field_silent.py 52 v13 v13=$F/agent_v13.py > $S/out/field_silent52_v13_new.out 2>&1; echo "exit $?" >> $S/out/field_silent52_v13_new.out
python3 -I -B $S/mirror_old/forks/fork_2/analysis/v14-candidates/field_silent.py 52 v13 v13=$F/agent_v13.py > $S/out/field_silent52_v13_old.out 2>&1; echo "exit $?" >> $S/out/field_silent52_v13_old.out
python3 -I -B $S/mirror_new/forks/fork_2/analysis/v14-candidates/field_silent.py 52 v16 v16=$F/agent_v16.py > $S/out/field_silent52_v16_new.out 2>&1; echo "exit $?" >> $S/out/field_silent52_v16_new.out
python3 -I -B $R/field_own.py 52 v12 v12=$F/agent_v12.py > $S/out/field_own52_v12_new.out 2>&1; echo "exit $?" >> $S/out/field_own52_v12_new.out
python3 -I -B $RO/field_own.py 52 v12 v12=$F/agent_v12.py > $S/out/field_own52_v12_old.out 2>&1; echo "exit $?" >> $S/out/field_own52_v12_old.out
echo pipeline done
