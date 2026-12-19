#!/usr/bin/env bash
# Run in private/oro, with a new working directory and matching archives.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v67-plan
Q=$A/v59-plan
C=$(cd "$(dirname "$0")" && pwd)
J=$1
archives=${ARCHIVES:-../../local-runs}
mkdir -p "$J"
N=$J/history
mkdir -p "$N"
if ! test -s "$N/sources.json";then
    python3 -IB "$P/trials-Codex.py" "$N" >"$N/sources.json" 2>"$N/layout.json"
fi
cmp "$N/sources.json" "$C/sources-Codex.json"
cmp "$N/arms/u66.py" "$A/../agent_v66.py"
echo "ea18f9d8d4d3cda3421e09a39f9c1f54308e2c4600edec5c0efed0463be3577b  $N/arms/bfp.py" |sha256sum -c -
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
bash "$Q/regression-Codex.sh" "$N" "$Q" bfp & pids+=("$!")
(study recorded "$P/recorded-Codex.py" "$N/arms/bfp.py" "$archives/fork2-v29-2026-12-17/paid"
 study keep "$Q/keep-Codex.py" "$N" bfp
 study legacy "$A/v58-plan/legacy-Codex.py" "$N" bfp) & pids+=("$!")
study retention "$Q/preserve-Codex.py" "$N" bfp & pids+=("$!")
(study rights "$P/rights-Codex.py" "$N"
 study questions "$P/questions-Codex.py" "$N") & pids+=("$!")
(study previous "$P/earlier-Codex.py" "$N"
 study changes "$P/changes-Codex.py" "$N"
 study fittings "$P/fittings-Codex.py" "$N") & pids+=("$!")
(study kitchen "$P/kitchen-Codex.py" "$N"
 study trace "$P/trace-Codex.py" "$N"
 study exceptions "$P/exceptions-Codex.py" "$N") & pids+=("$!")
study boundaries "$P/boundaries-Codex.py" "$N" & pids+=("$!")
study stores "$P/stores-Codex.py" "$N" & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
study residuals "$P/residuals-Codex.py" "$N"
python3 -IB "$C/history-Codex.py" "$N" >"$J/history.json"
