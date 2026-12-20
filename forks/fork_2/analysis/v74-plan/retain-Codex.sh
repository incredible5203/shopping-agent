#!/usr/bin/env bash
# Run from private/oro in a scratch directory with the regenerated trials.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v73-plan
D=$A/v74-plan
K=$1
arm=$2
shift 2
archives=${ARCHIVES:-../../local-runs}
study(){
    local label=$1 path=$2
    shift 2
    python3 -IB -X pycache_prefix="$K/cache" "$path" "$@" > "$K/$label.json" 2>"$K/$label.err" || { tail -12 "$K/$label.err";exit 1; }
    echo "$label" >> "$K/ok"
}
for job in "$@"; do
case $job in
histories) study histories "$P/study-Codex.py" "$K" histories all "$arm" ;;
contacts) study contacts "$P/study-Codex.py" "$K" contacts all "$arm" ;;
stores) study stores "$P/study-Codex.py" "$K" shops all "$arm" ;;
supplies) study supplies "$P/billing-Codex.py" "$K" u72 "$arm" ;;
bookbinding) study bookbinding "$P/bookbinding-Codex.py" "$K" u72 "$arm" ;;
darkroom) study darkroom "$A/v73-build/darkroom-Codex.py" "$K" v73 "$arm" ;;
woodwork) study woodwork "$A/v73-build/woodwork-Codex.py" "$K" v73 "$arm" ;;
dependencies) study dependencies "$P/dependencies-Codex.py" "$K" "$arm" ;;
recorded) study recorded "$D/recorded-Codex.py" "$K/arms/$arm.py" "$archives/fork2-v29-2026-12-17/paid" ;;
build)
    python3 -IB "$A/v59-build/builder-Codex.py" "$K/features" --prepare
    study build "$A/v71-plan/peer-Codex.py" "$K/features" "$K/arms/$arm.py" ;;
gates) study gates "$A/v54-plan/gates-Codex.py" "$K/arms/$arm.py" "$K/gates-$arm" "$archives/fork2-v24-2026-12-17/paid" ;;
team) python3 -IB "$A/v59-build/team-Codex.py" "$K/arms/$arm.py" "$K/public" > "$K/team.txt";echo team >> "$K/ok" ;;
*) exit 12;;
esac
done
