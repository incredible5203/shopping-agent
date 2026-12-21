#!/usr/bin/env bash
# Run in private/oro at this decision with matching local archives and Python 3.12.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v104-plan
study() {
    local module=$1
    shift
    python3 -IB "$J/$module-Codex.py" "$@"
}
bash "$A/v103-build/replay-Codex.sh" --check
if test "${1:-}" = --check;then
    for module in profile index routes;do study "$module" --check;done
    for module in repeat transition runtime timing verify audit gates;do study "$module";done
    study runtime --final
    exit
fi
q=$(mktemp -d)
p=$q/phase2
r=$q/phase3
echo "Replay in $q"
mkdir "$q/repeat"
study profile
study profile --repeat "$q/repeat"
study repeat "$q/repeat" --capture
for module in index ledger first routes;do study "$module";done
study transition --capture
study timing --capture
study trials "$q"
study refine "$p"
study renew "$r"
study contrast "$q" base103 core joined target
study contrast "$p" base103 solid
study contrast "$r" base103 renew
for d in "$q" "$p" "$r";do study shipping "$d";done
study reprice "$p" --capture
study reprice "$r" --revised --capture
study snapshot "$r" --capture
study path "$q"
study runtime "$p" --capture
study runtime "$r" --final --capture
study screen "$q" target
for pair in "$p solid" "$r renew";do
    dir=${pair% *}
    name=${pair##* }
    study screen "$dir" "$name"
    study full "$dir" "$name"
    study legacy "$dir" --capture
done
study supplement --capture
study verify --capture
study audit --capture
bash "$A/v74-plan/retain-Codex.sh" "$r" renew team build
study compat "$r" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid"
echo gates >> "$r/ok"
study gates "$r" --capture
