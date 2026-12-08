#!/bin/bash
# Recreate the staged engine bytes (stage/) and the replay working folders
# (wrec/ = recorded v22/v20 bytes, wdel/ = delivered v24/v21 bytes) that the
# single-family round-18 probes use. Git and the committed real-inference record
# hold the exact bytes, so none of this is committed. Run from anywhere.
set -eu
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0='*'
HERE=$(cd "$(dirname "$0")" && pwd); O=$(cd "$HERE/../../../../.." && pwd)
R=$O/notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro
mkdir -p "$HERE/stage"
git -C "$O" show 86830260:miners/01_single_precision/agent.py    > "$HERE/stage/S0-v22-86830260.py"
git -C "$O" show b393eeb4:miners/01_single_precision/agent_v1.py > "$HERE/stage/S1-v20-b393eeb4.py"
git -C "$O" show bbd0acdb:miners/01_single_precision/agent.py    > "$HERE/stage/S0-v24-bbd0acdb.py"
git -C "$O" show bbd0acdb:miners/01_single_precision/agent_v1.py > "$HERE/stage/S1-v21-bbd0acdb.py"
for w in wrec wdel; do
  rm -rf "$HERE/$w"; mkdir -p "$HERE/$w"; cp -r "$R/run1" "$R/run2" "$R/run3" "$HERE/$w/"
  for r in run1 run2; do grep '"episode": "S0:' "$R/$r/calls.jsonl" > "$HERE/$w/$r/calls.jsonl"; done
done
for r in run1 run2; do cp "$HERE/stage/S0-v22-86830260.py" "$HERE/wrec/$r/S0-86830260.py"; cp "$HERE/stage/S0-v24-bbd0acdb.py" "$HERE/wdel/$r/S0-bbd0acdb.py"; done
cp "$HERE/stage/S1-v20-b393eeb4.py" "$HERE/wrec/run3/S1-b393eeb4.py"; cp "$HERE/stage/S1-v21-bbd0acdb.py" "$HERE/wdel/run3/S1-bbd0acdb.py"
( cd "$HERE/stage" && sha256sum *.py )
echo "expected: bc5cd1dec0b5 (S0 v22), ea298fa09f94 (S1 v20), 5b9e9c5ac1a4 (S0 v24), c188340e3ead (S1 v21)"
echo "p0: python3 -I $R/replay_trace.py $HERE/{wrec,wdel}/{run1,run2}; python3 -I $R/replay_exceptions.py $HERE/{wrec,wdel}/run3 S1"
