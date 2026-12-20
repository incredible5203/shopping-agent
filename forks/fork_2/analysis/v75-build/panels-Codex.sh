#!/usr/bin/env bash
# Independent arm directories and scenario names isolate the paired cases.
set -euo pipefail
M=forks/fork_2/analysis/v75-plan
K=$1
python3 -IB "$M/trials-Codex.py" "$K" v74 i q iq is qs iqs s a d g iqsg t
cmp "$K/arms/t.py" "$K/checked/arms/t.py"
ids=()
for a in v74 t s;do bash "$M/selected-Codex.sh" "$K" "$a" > "$K/$a.log" 2>&1 & ids+=("$!");done
( bash "$M/panel-Codex.sh" "$K" iqs stress pack baskets expiry permission new duties fresh conflict
  for arm in iqs g iqsg;do python3 -IB "$M/meaning-Codex.py" "$K/arms/$arm.py" > "$K/meaning-$arm.json";done
  python3 -IB "$M/limits-Codex.py" "$K/arms/iqsg.py" > "$K/limits-iqsg.json" ) >"$K/iqs.log" 2>&1 & ids+=("$!")
for id in "${ids[@]}";do wait "$id";done
ids=()
( bash "$M/panel-Codex.sh" "$K" a stress pack
  bash "$M/panel-Codex.sh" "$K" d baskets permission
  python3 -IB "$M/late-Codex.py" "$K" v74 t a
  python3 -IB "$M/branch-Codex.py" "$K" v74 s t a > "$K/branch.json" ) & ids+=("$!")
( for arm in i q iq;do bash "$M/panel-Codex.sh" "$K" "$arm" stress baskets;done ) & ids+=("$!")
( for arm in is qs;do bash "$M/panel-Codex.sh" "$K" "$arm" stress baskets;done
  python3 -IB "$M/steps-Codex.py" "$K/review" > "$K/expanded.json" ) & ids+=("$!")
python3 -IB "$M/interaction-Codex.py" "$K/review" > "$K/coupled.json" & ids+=("$!")
for id in "${ids[@]}";do wait "$id";done
python3 -IB "$M/verify-Codex.py" "$K" --short > "$K/panels.json"
cmp "$K/outcomes.json.xz" "$M/outcomes-Codex.json.xz"
