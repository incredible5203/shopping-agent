#!/usr/bin/env bash
# From the pinned checkout and recorded controls. No paid inference.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v94-dependencies
P=$A/v94-plan
M=winners/research/race57-59-claude-review
q=$(mktemp -d)
echo "Run directory $q"
python3 -IB "$A/v85-plan/trials-Codex.py" "$q" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$q"
python3 -IB "$D/trials-Codex.py" "$q" > "$q/sources-Codex.json"
cmp "$D/sources-Codex.json" "$q/sources-Codex.json"
for k in compare-orders between read conditions shift mix components locals trace timing;do
    python3 -IB "$D/$k-Codex.py" "$q"
    case "$k" in
      compare-orders) label=orders ;;
      timing) continue ;;
      *) label=$k ;;
    esac
    for f in "$D/$label"-Codex.json*;do cmp "$f" "$q/${f##*/}";done
done
for n in survival cross coastal retention;do
    d="$q/focus/$n"
    mkdir -p "$d/arms"
    cp "$q/arms/"{linked94,base93}.py "$d/arms/"
    if test "$n" = retention;then
        bash "$D/retention-Codex.sh" "$d"
        for f in "$P"/retention-*.json*;do cmp "$f" "$d/${f##*/}";done
    else
        python3 -IB "$D/$n-Codex.py" "$d"
        for f in "$D/$n"-Codex.json*;do cmp "$f" "$d/${f##*/}";done
    fi
done
python3 -IB "$M/verify.py" --prepare "$q/review"
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py > "$q/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$q" linked94
bash "$D/panels-Codex.sh" "$q" linked94
python3 -IB "$D/panels-Codex.py" "$q" linked94
cmp "$A/v91-plan/waiver-state-Codex.json" "$q/waiver-state-Codex.json"
python3 -IB "$D/decision-Codex.py" --raw "$q"
bash "$D/selected-Codex.sh" "$q" linked94
python3 -IB "$D/checks-Codex.py" "$q"
cmp "$D/checks-Codex.json" "$q/checks-Codex.json"
bash "$D/verify-Codex.sh" --history
