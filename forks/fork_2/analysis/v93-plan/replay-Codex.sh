#!/usr/bin/env bash
# Full regeneration in a disposable checkout with the same peer inventory and local recordings.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v93-plan
M=winners/research/race57-59-claude-review
q=$(mktemp -d)
echo "Run directory $q"
python3 -IB "$A/v85-plan/trials-Codex.py" "$q" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$q"
python3 -IB "$D/trials-Codex.py" "$q" > "$q/sources-Codex.json"
cmp "$D/sources-Codex.json" "$q/sources-Codex.json"
mkdir -p "$q/contracts"
cp -r "$q/arms" "$q/contracts/"
python3 -IB "$D/matrix-Codex.py" "$q/contracts" run
for file in "$D"/matrix-*-Codex.json*;do cmp "$file" "$q/contracts/${file##*/}";done
for test in next paths shift mix timing;do
    python3 -IB "$D/$test-Codex.py" "$q"
    if test "$test" != timing;then
        for file in "$D/$test"-Codex.json*;do cmp "$file" "$q/${file##*/}";done
    fi
done
mkdir -p "$q/clock"
cp -r "$q/arms" "$q/clock/"
python3 -IB "$D/timing-Codex.py" "$q/clock"
for order in original flipped;do python3 -IB "$D/latency-Codex.py" "$q" "$order";done
python3 -IB "$D/latency-Codex.py" "$q"
for n in survival cross coastal retention;do
    d="$q/focus/$n"
    mkdir -p "$d/arms"
    cp "$q/arms/"{guard93,base92}.py "$d/arms/"
    if test "$n" = retention;then
        bash "$D/retention-Codex.sh" "$d"
        for f in "$D"/retention-*.json*;do cmp "$f" "$d/${f##*/}";done
    else
        python3 -IB "$D/$n-Codex.py" "$d"
        for f in "$D/$n"-Codex.json*;do cmp "$f" "$d/${f##*/}";done
    fi
done
python3 -IB "$M/verify.py" --prepare "$q/review"
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py > "$q/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$q" guard93
bash "$D/panels-Codex.sh" "$q" guard93
python3 -IB "$D/panels-Codex.py" "$q" guard93
cmp "$A/v91-plan/waiver-state-Codex.json" "$q/waiver-state-Codex.json"
python3 -IB "$D/decision-Codex.py" --raw "$q"
cmp "$D/observations-Codex.json" "$q/observations-Codex.json"
bash "$D/selected-Codex.sh" "$q" guard93
python3 -IB "$D/checks-Codex.py" "$q"
cmp "$D/checks-Codex.json" "$q/checks-Codex.json"
bash "$D/verify-Codex.sh"
