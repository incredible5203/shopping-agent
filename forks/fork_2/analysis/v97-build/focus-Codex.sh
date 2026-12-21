#!/usr/bin/env bash
set -euo pipefail
a=forks/fork_2/analysis
B97=$a/v97-build
q=$1
pids=()
for n in survival cross coastal;do
 p="$q/focus/$n";mkdir -p "$p/arms";cp "$q/arms/pair97.py" "$p/arms/"
 python3 -IB "$B97/studies-Codex.py" "$p" "$n" > "$q/$n.log" 2>&1 & pids+=("$!")
done
for k in 'refusal,journals,dialogue' 'contracts,terms,recipient,trace' 'medals,ribbons' 'garden,objects,edges' 'cancellation,continuation,slice,evidence,stages';do
 python3 -IB "$B97/studies-Codex.py" "$q" compare pair97 "$k" > "$q/$k.log" 2>&1 & pids+=("$!")
done
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
python3 -IB "$B97/studies-Codex.py" "$q" panels pair97
echo FOCUS_OK
p="$q/focus/retention"
mkdir -p "$p/arms";cp "$q/arms/"{pair97,base93}.py "$p/arms/"
for n in shops dialogue;do
 python3 -IB "$B97/studies-Codex.py" "$p" retention "$n" > "$p/$n.log" 2>&1
done
bash "$a/v87-plan/run-edits-Codex.sh" "$p" pair97
python3 -IB "$a/v87-plan/fresh-edit-Codex.py" "$p" pair97
python3 -IB "$B97/weaving-Codex.py" "$p"
python3 -IB "$B97/weaving-Codex.py" "$p" --edits
for n in shops dialogue;do cmp "$a/v94-plan/retention-$n.json" "$p/retention-$n.json";done
echo RETAINED_OK
