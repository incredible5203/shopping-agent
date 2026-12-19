#!/usr/bin/env bash
# Run in private/oro, with a new working directory and matching archives.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v66-plan
Q=$A/v59-plan
C=$(cd "$(dirname "$0")" && pwd)
J=$1
archives=${ARCHIVES:-../../local-runs}
mkdir -p "$J"
N=$J/history
mkdir -p "$N"
python3 -IB "$C/refine-Codex.py" "$N" >"$N/sources.json"
cmp "$N/sources.json" "$C/sources-Codex.json"
cmp "$N/arms/u65.py" "$A/../agent_v65.py"
echo "a65012ac61ee8fff5baa1b49c31a1f9d2d6db4c6b370d8d10c4583ee92f74c5d  $N/arms/cny.py" |sha256sum -c -
study(){
    local label=$1 path=$2
    shift 2
    python3 -IB -X pycache_prefix="$N/cache" "$path" "$@" > "$N/$label.json" 2> "$N/$label.err" || {
        tail -10 "$N/$label.err" >&2
        return 1
    }
    echo "Completed $label"
}
pids=()
bash "$Q/regression-Codex.sh" "$N" "$Q" cny & pids+=("$!")
(study recorded "$C/recorded-Codex.py" "$N/arms/cny.py" "$archives/fork2-v29-2026-12-17/paid"
 study keep "$Q/keep-Codex.py" "$N" cny
 study legacy "$A/v58-plan/legacy-Codex.py" "$N" cny) & pids+=("$!")
study retention "$Q/preserve-Codex.py" "$N" cny & pids+=("$!")
(study authority "$P/authority-Codex.py" "$N"
 study sequences "$P/sequences-Codex.py" "$N"
 study conditions "$P/conditions-Codex.py" "$N") & pids+=("$!")
(study previous "$P/earlier-Codex.py" "$N"
 study boundaries "$P/boundaries-Codex.py" "$N") & pids+=("$!")
(study audio "$P/audio-Codex.py" "$N"
 study changes "$P/changes-Codex.py" "$N"
 study fittings "$P/fittings-Codex.py" "$N") & pids+=("$!")
study stores "$P/stores-Codex.py" "$N" & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
for label in trace residuals;do study "$label" "$P/$label-Codex.py" "$N";done
python3 -IB "$C/history-Codex.py" "$N" >"$J/history.json"
