#!/bin/sh
# Rebuild every output from the harvests (read-only). Run from anywhere.
B=/tmp/claude-0/s/135468745016/scratchpad/curlew2-races
H=/work/_tensor/oro/harvest
python3 -I $B/tools/load.py $H/race50-2026-12-11/raw $B/cache/r50.jsonl.gz &
python3 -I $B/tools/load.py $H/race51-2026-12-12/raw $B/cache/r51.jsonl.gz &
python3 -I $B/tools/load.py $H/race52-2026-12-13/raw2 $B/cache/r52.jsonl.gz &
wait
for r in r50 r51 r52; do python3 -I $B/tools/analyze.py $r > $B/out/$r.txt 2>&1 & done; wait
python3 -I $B/tools/summary.py S > $B/out/summary_CS.txt
python3 -I $B/tools/summary.py T > $B/out/summary_CT.txt
python3 -I $B/tools/refusals.py r50 r51 r52 > $B/out/refusals.txt
python3 -I $B/tools/conversion.py r50 r51 r52 > $B/out/conversion.txt
python3 -I $B/tools/relist_yield.py r50 r51 r52 > $B/out/relist_yield.txt
python3 -I $B/tools/named_vs_heard.py r50 r51 r52 > $B/out/named_vs_heard.txt
for r in r50 r51 r52; do python3 -I $B/tools/task_diff.py $r S > $B/out/${r}_taskdiff_CS.txt; python3 -I $B/tools/task_diff.py $r T > $B/out/${r}_taskdiff_CT.txt; done
echo done
