#!/usr/bin/env bash
# Run in private/oro at the decision commit, with the original local fixtures for remeasurement.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v105-plan
study(){
    local module=$1
    shift
    python3 -IB "$J/$module-Codex.py" "$@"
}
bash "$A/v104-build/replay-Codex.sh" --check
if test "${1:-}" = --check;then
    for module in profile index routes;do study "$module" --check;done
    for module in repeat transition branches buyer audit verify gates runtime;do study "$module";done
    exit
fi
q=$(mktemp -d)
echo "Replay in $q"
mkdir "$q/repeat"
study profile
study profile --repeat "$q/repeat"
study repeat "$q/repeat" --capture
for module in index ledger first routes;do study "$module";done
study transition --capture
study timing --capture
study trials "$q"
study contrast "$q" base104 guarded joint scoped
study buyer "$q" base104 guarded wide scoped
study branches "$q"
for name in guarded scoped;do
    study screen "$q" "$name"
    study full "$q" "$name"
done
study legacy "$q" --capture
study sellers "$q" --capture
study runtime "$q"
study supplement --capture
study audit --capture
study verify --capture
bash "$A/v74-plan/retain-Codex.sh" "$q" scoped team build
study compat "$q" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid"
echo gates >> "$q/ok"
study gates "$q" --capture
