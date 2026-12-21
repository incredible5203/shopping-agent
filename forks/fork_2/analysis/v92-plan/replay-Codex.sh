#!/usr/bin/env bash
# From private/oro, use CPython 3.12.15, the same peers and original local recordings.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v92-plan
w=$(mktemp -d)
echo "Scratch directory $w"
python3 -IB "$A/v85-plan/trials-Codex.py" "$w" --archive
python3 -IB "$A/v74-plan/prepare-Codex.py" "$w"
python3 -IB "$D/trials-Codex.py" "$w"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$w/review"
(cd "$w/review/problem_pack" && python3 -IB test_simstore.py > "$w/store.log" 2>&1)
bash "$A/v84-plan/compare-Codex.sh" "$w" terms92
bash "$D/panels-Codex.sh" "$w" terms92
python3 -IB "$D/panels-Codex.py" "$w" terms92
cmp "$w/waiver-state-Codex.json" "$A/v91-plan/waiver-state-Codex.json"
bash "$D/selected-Codex.sh" "$w" terms92
python3 -IB "$D/checks-Codex.py" "$w"
cmp "$D/checks-Codex.json" "$w/checks-Codex.json"
mkdir -p "$w/targeted/arms"
cp "$w/arms/"{terms92,base91}.py "$w/targeted/arms/"
bash "$D/retention-Codex.sh" "$w/targeted"
for f in "$D"/retention-*.json*;do cmp "$w/targeted/${f##*/}" "$f";done
# Separate the historical new/scope outputs from the later buyer-contract panels.
q=$w/trials
mkdir -p "$q/arms"
cp "$w/arms/"{base91,terms92,literal92,slim,nested,numeral,lock,unit}.py "$q/arms/"
for n in wording currency new scope studio field paper;do
    python3 -IB "$D/dialogue-Codex.py" "$q" "$n"
    for f in "$D/dialogue-$n-Codex.json"*;do cmp "$q/${f##*/}" "$f";done
    python3 -IB "$D/paths-Codex.py" "$q" "$n"
    for f in "$D/paths-$n-Codex.json"*;do cmp "$q/${f##*/}" "$f";done
done
for mode in cross coastal survival mix types basket revision;do
    q=$w/$mode
    mkdir -p "$q/arms"
    cp "$w/arms/"{terms92,base91}.py "$q/arms/"
    case "$mode" in
      basket|revision) python3 -IB "$D/side-effects-Codex.py" "$q" "$mode" ;;
      *) python3 -IB "$D/$mode-Codex.py" "$q" ;;
    esac
    for f in "$D/$mode"-Codex.json*;do cmp "$q/${f##*/}" "$f";done
done
bash "$D/verify-Codex.sh"
