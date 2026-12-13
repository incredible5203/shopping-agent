#!/bin/bash
# heard_by_shape, properties_per_run, question_width on races 49-52 with pre- and post-repair membership (scratch mirrors)
S=/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge
H=/work/_tensor/oro/harvest
declare -A RAW=( [49]=$H/race49-2026-12-10/raw [50]=$H/race50-2026-12-11/raw [51]=$H/race51-2026-12-12/raw [52]=$H/race52-2026-12-13/raw2 )
for r in 49 50 51 52; do
  AG=$(python3 -I -c "import json; print(' '.join(sorted(repr(a['agent_name']) for a in json.load(open('${RAW[$r]}/race-selection.json'))['agents'])))")
  for t in heard_by_shape properties_per_run question_width; do
    for M in mirror_old mirror_new; do
      ( cd $S/out && eval python3 -I -B $S/$M/forks/fork_2/analysis/tools/$t.py ${RAW[$r]} --agents $AG > $S/out/rd_${t}_${r}_${M}.out 2>&1; echo "exit $?" >> $S/out/rd_${t}_${r}_${M}.out ) &
    done
  done
  wait
done
for r in 49 50 51 52; do for t in heard_by_shape properties_per_run question_width; do
  if cmp -s $S/out/rd_${t}_${r}_mirror_old.out $S/out/rd_${t}_${r}_mirror_new.out; then echo "race $r $t: byte-identical ($(tail -1 $S/out/rd_${t}_${r}_mirror_new.out))"; else echo "race $r $t: DIFFERS ($(diff $S/out/rd_${t}_${r}_mirror_old.out $S/out/rd_${t}_${r}_mirror_new.out | grep -c '^[<>]') lines)"; fi
done; done
