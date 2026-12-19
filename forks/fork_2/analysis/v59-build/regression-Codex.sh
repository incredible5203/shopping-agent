#!/usr/bin/env bash
# From private/oro. Run against the exact generated trial or installed bytes.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v59-plan
R=$(dirname "$0")
J=$1
K=gfmj
archives=${ARCHIVES:-../../local-runs}
mkdir -p "$J"
if [[ ! -s "$J/sources.json" ]];then python3 -IB "$R/resolve-Codex.py" "$J" > "$J/sources.json";fi
echo "18c26f49e829db492aae60e662458411b8fe289c0757f81e6eb03590558ea66a  $J/arms/$K.py" |sha256sum -c -
if [[ -f "$A/../agent_v59.py" ]];then cmp "$J/arms/$K.py" "$A/../agent_v59.py";fi
run_case(){
    local label=$1 path=$2
    shift 2
    python3 -IB -X pycache_prefix="$J/cache" "$path" "$@" > "$J/$label.json" 2> "$J/$label.err" || {
        tail -14 "$J/$label.err" >&2
        return 1
    }
    echo "Completed $label"
}
pids=()
bash "$P/regression-Codex.sh" "$J" "$P" "$K" & pids+=("$!")
(run_case recorded "$R/recorded-Codex.py" "$J/arms/$K.py" "$archives/fork2-v29-2026-12-17/paid"
 run_case keep "$P/keep-Codex.py" "$J" "$K"
 run_case legacy "$A/v58-plan/legacy-Codex.py" "$J" "$K") & pids+=("$!")
run_case retention "$P/preserve-Codex.py" "$J" "$K" & pids+=("$!")
(run_case outdoor "$P/outdoor-Codex.py" "$J" u58 "$K"
 run_case trace "$P/trace-Codex.py" "$J" u58 "$K"
 run_case experiments "$P/experiments-Codex.py" "$J" u58 "$K") & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
