#!/bin/bash
# The paid wave of fork_3 v4 (build-log-agent-v4.md): J3 + J4 (v4, v3's cells, seed 0) and JC (v4 and the C arm on
# the seven one-item tasks that hold a need back, cells A-D, seeds 0-3). At most MAX runs at once. Each line of the
# wave log is one run's runner line; the key file is read by the runners by path and never printed.
# usage: run_wave_v4.sh OUT_BASE [MAX]
set -u
D=/work/_tensor/oro/private/oro/forks/fork_3/analysis/v4-build
OUT=$1; MAX=${2:-10}
JC_TASKS="t-0040fbe66b t-108fbf1075 t-20fcb00ff0 t-3254025544 t-4c419a2ae3 t-6fd2a792df t-e622afe641"
mkdir -p "$OUT/f3v4" "$OUT/f3v4-jc"
LOG=$OUT/wave.log
echo "start $(date -u +%H:%M:%S)" >> "$LOG"
jobs_list() {
  for c in A B C D; do echo "$D/run_f3v4_cell.sh|$OUT/f3v4|$c|0|1.0|"; done
  echo "$D/run_f3v4_cell.sh|$OUT/f3v4|K2|0|0.8|"; echo "$D/run_f3v4_cell.sh|$OUT/f3v4|K3|0|0.6|"
  echo "$D/run_f3v4_cell.sh|$OUT/f3v4|K4|0|0.5|"; echo "$D/run_f3v4_cell.sh|$OUT/f3v4|K5|0|0.5|"
  for s in 0 1 2 3; do for c in A B C D; do for r in run_f3v4_cell.sh run_f3v4c_cell.sh; do
    echo "$D/$r|$OUT/f3v4-jc|$c|$s|0.40|$JC_TASKS"; done; done; done
}
while IFS='|' read -r runner root cell seed limit tasks; do
  while [ "$(jobs -rp | wc -l)" -ge "$MAX" ]; do wait -n; done
  ( bash "$runner" "$root" "$cell" "$seed" "$limit" ${tasks:+"$tasks"} < /dev/null >> "$LOG" ) &
done < <(jobs_list)
wait
echo "end $(date -u +%H:%M:%S)" >> "$LOG"
