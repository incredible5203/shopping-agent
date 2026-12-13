#!/bin/bash
# field_divergence on races 49-52 with the pre-repair and post-repair membership.cart_lines (scratch mirrors), all agents
S=/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge
H=/work/_tensor/oro/harvest
declare -A RAW=( [49]=$H/race49-2026-12-10/raw [50]=$H/race50-2026-12-11/raw [51]=$H/race51-2026-12-12/raw [52]=$H/race52-2026-12-13/raw2 )
for r in 49 50 51 52; do
  AG=$(python3 -I -c "import json; print(' '.join(sorted(repr(a['agent_name']) for a in json.load(open('${RAW[$r]}/race-selection.json'))['agents'])))")
  for M in mirror_old mirror_new; do
    ( cd $S/out && eval python3 -I -B $S/$M/forks/fork_2/analysis/tools/field_divergence.py ${RAW[$r]} --agents $AG > $S/out/fd_${r}_${M}.out 2>&1; echo "exit $?" >> $S/out/fd_${r}_${M}.out ) &
  done
done
wait
for r in 49 50 51 52; do if cmp -s $S/out/fd_${r}_mirror_old.out $S/out/fd_${r}_mirror_new.out; then echo "race $r: byte-identical"; else echo "race $r: DIFFERS"; diff $S/out/fd_${r}_mirror_old.out $S/out/fd_${r}_mirror_new.out | head -40; fi; done
