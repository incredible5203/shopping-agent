#!/bin/bash
# The paid wave of fork_3 v5 (build-log-agent-v5.md): J3 + J4 (v5, v4's cells, seed 0) and JC2 (v5 and its C arm on the
# seven one-item tasks that hold a need back, cells P, N, Dp and A, seeds 0-3). At most MAX runs at once.
# usage: run_wave_v5.sh OUT_BASE [MAX]
set -u
D=/work/_tensor/oro/private/oro/forks/fork_3/analysis/v5-build
OUT=$1; MAX=${2:-10}
JC_TASKS="t-0040fbe66b t-108fbf1075 t-20fcb00ff0 t-3254025544 t-4c419a2ae3 t-6fd2a792df t-e622afe641"
mkdir -p "$OUT/f3v5" "$OUT/f3v5-jc2"
LOG=$OUT/wave-v5.log
echo "start $(date -u +%H:%M:%S)" >> "$LOG"
jobs_list() {
  for c in A B C D; do echo "$OUT/f3v5|$c|0|1.0|f3v5|"; done
  echo "$OUT/f3v5|K2|0|0.8|f3v5|"; echo "$OUT/f3v5|K3|0|0.6|f3v5|"; echo "$OUT/f3v5|K4|0|0.5|f3v5|"; echo "$OUT/f3v5|K5|0|0.5|f3v5|"
  for s in 0 1 2 3; do for c in P N Dp A; do for a in f3v5 f3v5c; do echo "$OUT/f3v5-jc2|$c|$s|0.40|$a|$JC_TASKS"; done; done; done
}
while IFS='|' read -r root cell seed limit arm tasks; do
  while [ "$(jobs -rp | wc -l)" -ge "$MAX" ]; do wait -n; done
  ( bash "$D/run_f3v5_cell.sh" "$root" "$cell" "$seed" "$limit" "$arm" ${tasks:+"$tasks"} < /dev/null >> "$LOG" ) &
done < <(jobs_list)
wait
echo "end $(date -u +%H:%M:%S)" >> "$LOG"
