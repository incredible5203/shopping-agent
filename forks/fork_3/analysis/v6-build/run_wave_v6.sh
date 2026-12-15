#!/bin/bash
# The paid waves of fork_3 v6 (build-log-agent-v6.md), in the plan's order. At most MAX runs at once.
#   jc3:       JC3 (O1): v6 and its C arm on JC2's seven one-item tasks, cells P, N, Dp and A, seeds 4-7 (32 runs).
#   main ARM:  J5 (ARM on v5's cells A-D and K2-K5, seed 0) and CE1 (ARM on KE2 and KE3, seed 0), on the arm JC3 chose.
# usage: run_wave_v6.sh OUT_BASE jc3|main [ARM] [MAX]
set -u
D=/work/_tensor/oro/private/oro/forks/fork_3/analysis/v6-build
OUT=$1; PHASE=$2; ARM=${3:-f3v6}; MAX=${4:-10}
JC_TASKS="t-0040fbe66b t-108fbf1075 t-20fcb00ff0 t-3254025544 t-4c419a2ae3 t-6fd2a792df t-e622afe641"
mkdir -p "$OUT/f3v6-jc3" "$OUT/$ARM-j5"
LOG=$OUT/wave-v6-$PHASE.log
echo "start $(date -u +%H:%M:%S)" >> "$LOG"
jobs_list() {
  if [ "$PHASE" = jc3 ]; then
    for s in 4 5 6 7; do for c in P N Dp A; do for a in f3v6 f3v6c; do echo "$OUT/f3v6-jc3|$c|$s|0.40|$a|$JC_TASKS"; done; done; done
  else
    for c in A B C D; do echo "$OUT/$ARM-j5|$c|0|1.0|$ARM|"; done
    echo "$OUT/$ARM-j5|K2|0|0.8|$ARM|"; echo "$OUT/$ARM-j5|K3|0|0.6|$ARM|"; echo "$OUT/$ARM-j5|K4|0|0.5|$ARM|"; echo "$OUT/$ARM-j5|K5|0|0.5|$ARM|"
    echo "$OUT/$ARM-j5|KE2|0|1.0|$ARM|"; echo "$OUT/$ARM-j5|KE3|0|1.0|$ARM|"
  fi
}
while IFS='|' read -r root cell seed limit arm tasks; do
  while [ "$(jobs -rp | wc -l)" -ge "$MAX" ]; do wait -n; done
  ( bash "$D/run_f3v6_cell.sh" "$root" "$cell" "$seed" "$limit" "$arm" ${tasks:+"$tasks"} < /dev/null >> "$LOG" ) &
done < <(jobs_list)
wait
echo "end $(date -u +%H:%M:%S)" >> "$LOG"
