#!/bin/bash
# The paid wave of fork_3 v7 (build-log-agent-v7.md): J5 (v7 on v6's cells A-D and K2-K5, seed 0), CE1 (v7 on KE2 and
# KE3), KL (KL2 and KL3, v7 and v6) and CE0 (the one-item tasks with checkout_events, v7 and v6). At most MAX runs at once.
# usage: run_wave_v7.sh OUT_BASE [MAX]
set -u
D=/work/_tensor/oro/private/oro/forks/fork_3/analysis/v7-build
OUT=$1; MAX=${2:-10}
mkdir -p "$OUT/f3v7-j5" "$OUT/f3v6-base"
LOG=$OUT/wave-v7.log
echo "start $(date -u +%H:%M:%S)" >> "$LOG"
jobs_list() {
  for c in A B C D; do echo "$OUT/f3v7-j5|$c|0|1.0|f3v7"; done
  echo "$OUT/f3v7-j5|K2|0|0.8|f3v7"; echo "$OUT/f3v7-j5|K3|0|0.6|f3v7"; echo "$OUT/f3v7-j5|K4|0|0.5|f3v7"; echo "$OUT/f3v7-j5|K5|0|0.5|f3v7"
  echo "$OUT/f3v7-j5|KE2|0|1.0|f3v7"; echo "$OUT/f3v7-j5|KE3|0|1.0|f3v7"
  for a in f3v7 f3v6; do r=$OUT/f3v7-j5; [ $a = f3v6 ] && r=$OUT/f3v6-base
    echo "$r|KL2|0|0.8|$a"; echo "$r|KL3|0|0.6|$a"; echo "$r|CE0|0|1.0|$a"; done
}
while IFS='|' read -r root cell seed limit arm; do
  while [ "$(jobs -rp | wc -l)" -ge "$MAX" ]; do wait -n; done
  ( bash "$D/run_f3v7_cell.sh" "$root" "$cell" "$seed" "$limit" "$arm" < /dev/null >> "$LOG" ) &
done < <(jobs_list)
wait
echo "end $(date -u +%H:%M:%S)" >> "$LOG"
