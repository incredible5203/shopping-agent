#!/bin/bash
# Run the repo's field_silent.py (unchanged) for v13 and v14 on races 49-51, cwd = scratch work dir (its pickles land there).
FS=/work/_tensor/oro/private/oro/forks/fork_2/analysis/v14-candidates/field_silent.py
V14=/work/_tensor/oro/private/oro/forks/fork_2/agent.py
OUT=/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/out
for R in 49 50 51; do
  cd /tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/work/race$R
  python3 -I $FS $R v13 > $OUT/field_silent${R}_v13.out 2> $OUT/field_silent${R}_v13.err
  python3 -I $FS $R v14 v14=$V14 > $OUT/field_silent${R}_v14.out 2> $OUT/field_silent${R}_v14.err
done
echo ALLDONE > $OUT/field_silent.done
