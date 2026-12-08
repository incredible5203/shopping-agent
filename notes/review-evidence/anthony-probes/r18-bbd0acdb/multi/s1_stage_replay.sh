#!/bin/bash
# s1: stage delivered M0/M1 bytes (+ M1 v19 control) and run the briefing's replay tools unchanged.
set -u
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0='*'
O=/work/_tensor/oro/private/oro
R=$O/notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro
W="$(cd "$(dirname "$0")" && pwd)/stage"
rm -rf "$W"; mkdir -p "$W"/run1 "$W"/run2 "$W"/run3_v22 "$W"/run3_v19
for r in run1 run2; do grep '"episode": "M0:' $R/$r/calls.jsonl > "$W"/$r/calls.jsonl; done
for v in v22 v19; do grep '"episode": "M1:' $R/run3/calls.jsonl > "$W"/run3_$v/calls.jsonl; done
cp $O/miners/02_multi_optimizer/agent.py "$W"/run1/M0-bbd0acdb.py
cp $O/miners/02_multi_optimizer/agent.py "$W"/run2/M0-bbd0acdb.py
cp $O/miners/02_multi_optimizer/agent_v1.py "$W"/run3_v22/M1-bbd0acdb.py
git -C $O show b393eeb4:miners/02_multi_optimizer/agent_v1.py > "$W"/run3_v19/M1-b393eeb4.py
echo "== identities"; sha256sum "$W"/run*/M*.py; wc -c "$W"/run*/M*.py
git -C $O show 86830260:miners/02_multi_optimizer/agent.py | cmp - $O/miners/02_multi_optimizer/agent.py && echo "M0 delivered == 86830260 (hot2 payload b5690509)"
for r in run1 run2; do echo "== replay_trace $r (M0 delivered)"; python3 -I $R/replay_trace.py "$W"/$r; done
for v in v22 v19; do echo "== replay_exceptions run3_$v (M1)"; python3 -I $R/replay_exceptions.py "$W"/run3_$v M1; done
