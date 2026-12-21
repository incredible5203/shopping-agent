#!/usr/bin/env bash
# From private/oro at this decision commit, with the historical local test fixtures.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v106-plan
J=$P/recheck
study(){
    local name=$1
    shift
    python3 -IB "$J/$name-Codex.py" "$@"
}
if test "${1:-}" = --check;then
    pids=()
    (study verify && study gates) & pids+=("$!")
    (study actions && study path && study prior) & pids+=("$!")
    (study interrupt && study limits) & pids+=("$!")
    (study runtime) & pids+=("$!")
    status=0
    for pid in "${pids[@]}";do wait "$pid"||status=1;done
    exit "$status"
fi
bash "$P/replay-Codex.sh" --check
q=$(mktemp -d)
echo "Replaying in $q"
python3 -IB "$P/trials-Codex.py" "$q"
study variants "$q"
study interrupt "$q" base105 inscribed stable strict compact scoped clear
study limits "$q" base105 inscribed scoped clear
study path "$q" base105 inscribed scoped clear
study actions --capture
study prior "$q"
study runtime "$q"
study previous screen "$q" scoped
study previous full "$q" scoped
study previous legacy "$q" --capture
study previous sellers "$q" --capture
study verify --capture
bash "$A/v74-plan/retain-Codex.sh" "$q" scoped team build
study previous compat "$q" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid"
echo gates >> "$q/ok"
study gates "$q" --capture
