#!/usr/bin/env bash
# Run from private/oro at the decision commit. Full generation writes to a new study directory.
set -euo pipefail
A=forks/fork_2/analysis
J=$A/v95-plan
if test "${1:-}" = --check;then
    python3 -IB "$A/v94-build/verify-Codex.py" --frozen
    for study in index trials compare turns extend finish decision residual cost verify;do
        python3 -IB "$J/$study-Codex.py" --check
    done
    exit 0
fi
q=$(mktemp -d)
d=$(mktemp -d "$A/replay95.XXXXXXXX")
printf 'Scratch programs %s\nReplayed study %s\n' "$q" "$d"
cp "$J"/*-Codex.py "$d/"
python3 -IB "$d/index-Codex.py"
python3 -IB "$d/trials-Codex.py" "$q" > "$d/sources-Codex.json"
python3 -IB "$d/compare-Codex.py" "$q"
python3 -IB "$d/compare-Codex.py" "$q" --mixed > "$d/mixed-Codex.json"
for study in turns extend finish decision probes residual cost;do
    python3 -IB "$d/$study-Codex.py" "$q"
done
python3 -IB "$d/decision-Codex.py" "$q" --mixed
python3 -IB "$d/verify-Codex.py" --installed
for f in "$J"/*.json "$J"/*.xz "$J"/*.tsv;do
    case "${f##*/}" in cost-Codex.*) continue ;; esac
    cmp "$f" "$d/${f##*/}"
done
