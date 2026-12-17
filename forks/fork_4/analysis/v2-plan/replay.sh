#!/usr/bin/env bash
# Run from private/oro. Only diagnostic copies are written under /tmp.
set -euo pipefail
fork=forks/fork_4
here="$fork/analysis/v2-plan"
out=/tmp/oro-f4-v1/v2-research/replay
mkdir -p "$out"
check_result() {
    local name="$1"
    shift
    python3 -IB "$here/$1.py" "${@:2}" > "$out/$name.json"
    cmp "$out/$name.json" "$here/$name.json"
    printf 'Matched %s\n' "$name"
}
check_result spend spend_probe "$fork"
check_result price-recovery price_recovery "$fork"
check_result topic-contrasts topic_contrasts
check_result observations compare_arms
check_result followup followup
check_result boundaries boundaries
check_result selection boundaries later reference plan with_cost
check_result compact boundaries spent compact
check_result preservation preservation
check_result compact-guards preservation spent compact
python3 -IB "$here/proposals.py" compact
check_result audit-v1 audit_final "$fork/dist/agent.py"
check_result audit-compact audit_final /tmp/oro-f4-v1/v2-research/compact.py
check_result recheck recheck
check_result invariance invariance
check_result rechecked-guards preservation named amended binding bounded
python3 -IB "$here/verify.py"
