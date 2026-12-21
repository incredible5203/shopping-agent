#!/usr/bin/env bash
# Run in private/oro at the decision commit, retaining the original local fixtures for remeasurement.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v106-plan
study(){
    local module=$1
    shift
    python3 -IB "$J/$module-Codex.py" "$@"
}
if test "${1:-}" = --check;then
    pids=()
    bash "$A/v105-build/replay-Codex.sh" --check & pids+=("$!")
    (study index --check && study profile --check && study repeat && study transition) & pids+=("$!")
    (study routes --check && study branches && study decisions && study intent) & pids+=("$!")
    (study buyer && study literal && study audit && study runtime) & pids+=("$!")
    (study verify && study gates) & pids+=("$!")
    status=0
    for pid in "${pids[@]}";do wait "$pid"||status=1;done
    exit "$status"
fi
bash "$A/v105-build/replay-Codex.sh" --check
q=$(mktemp -d)
echo "Replay in $q"
mkdir "$q/repeat" "$q/continuity"
study profile
study profile --repeat "$q/repeat"
study repeat "$q/repeat" --capture
for module in index ledger first routes;do study "$module";done
study transition --capture
study timing --capture
study trials "$q"
study contrast "$q" base105 both joined stable inscribed
cp -r "$q/arms" "$q/meta.json" "$q/continuity/"
study continuity "$q/continuity"
study buyer "$q" base105 stable both strict inscribed
study branches "$q"
study literal "$q"
study intent "$q"
for name in stable inscribed;do
    study screen "$q" "$name"
    study full "$q" "$name"
done
study decisions --capture
study legacy "$q" --capture
study sellers "$q" --capture
study runtime "$q"
study supplement --capture
study audit --capture
study verify --capture
bash "$A/v74-plan/retain-Codex.sh" "$q" inscribed team build
study compat "$q" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid"
echo gates >> "$q/ok"
study gates "$q" --capture
