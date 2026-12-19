#!/usr/bin/env bash
# Run in private/oro. Only disposable trial sources are written.
set -euo pipefail
U=forks/fork_2/analysis/v51-race58
T=forks/fork_2/analysis/v51-plan
work=$(mktemp -d)
printf 'Temporary directory %s\n' "$work"
python3 -IB "$T/audit-Codex.py" "$@" > "$work/audit.json"
cmp "$work/audit.json" "$T/audit-Codex.json"
python3 -IB "$T/trials-Codex.py" "$work/arms" "$@" > "$work/sources.json"
cmp "$work/sources.json" "$T/sources-Codex.json"
for group in duty frozen limits answers
do
    case "$group" in
        duty|frozen) python3 -IB "$T/compare-Codex.py" "$work" "$group" ;;
        *) python3 -IB "$T/$group-Codex.py" "$work" ;;
    esac > "$work/$group.json"
    cmp "$work/$group.json" "$T/$group-Codex.json"
    printf 'Verified previous %s\n' "$group"
done
python3 -IB "$U/field-Codex.py" "$work/events.csv" > "$work/field.json"
cmp "$work/events.csv" "$U/events-Codex.csv"
cmp "$work/field.json" "$U/field-Codex.json"
for group in receipts shops questions scope
do
    python3 -IB "$U/$group-Codex.py" "$work" > "$work/$group.json"
    cmp "$work/$group.json" "$U/$group-Codex.json"
    printf 'Verified %s\n' "$group"
done
python3 -IB "$U/check-Codex.py" > "$work/check.json"
cmp "$work/check.json" "$U/check-Codex.json"
printf 'Evidence reproduced. Submission remains blocked by local defects.\n'
