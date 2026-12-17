#!/usr/bin/env bash
# Run offline from private/oro. Rebuild and peer checks are separate because other working lines may change.
set -euo pipefail
here=forks/fork_4/analysis/v2-build
agent=forks/fork_4/dist/agent.py
base=/tmp/oro-f4-v1/v2-work
python3 -IB "$here/verify.py"
mkdir -p "$base"
work=$(mktemp -d "$base/replay.XXXXXXXX")
compare_result() {
    local result=$1 script=$2
    shift 2
    python3 -IB "$here/$script.py" "$@" > "$work/$result.json"
    cmp "$work/$result.json" "$here/out/$result.json"
    printf 'Matched %s\n' "$result"
}
compare_result neutral neutral
compare_result stages stages "$agent"
compare_result paired paired "$agent"
compare_result execution execution "$agent"
for script in lifecycle scope independent/fresh independent/holdout independent/signoff; do
    name=$(basename "$script")
    compare_result "$name-v1" "$script" "$base/v1.py"
    compare_result "$name" "$script" "$agent"
done
printf 'Replay directory %s\n' "$work"
