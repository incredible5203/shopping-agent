#!/usr/bin/env bash
# From private/oro in a clean v96 checkout with the v95 retained study and local archives.
set -euo pipefail
F=forks/fork_2
a=$F/analysis
B96=$a/v96-build
if test "${1:-}" = --check;then
  python3 -IB "$B96/verify-Codex.py" --frozen
  exit
fi
ref=${1:?Supply the v95 retained-proof95 directory with its complete observations}
q=$(mktemp -d)
h=$q/retained-terms96
echo "Replay in $q"
mkdir -p "$h/arms"
python3 -IB "$a/v85-plan/trials-Codex.py" "$q" --archive
python3 -IB "$a/v74-plan/prepare-Codex.py" "$q"
python3 -IB "$B96/implement-Codex.py" "$q"
cp "$F/agent_v95.py" "$q/arms/base95.py"
cp "$F/agent_v93.py" "$q/arms/base93.py"
python3 -IB - "$q" "$B96" <<'PY'
import sys,json,runpy
from pathlib import Path
q,h=map(Path,sys.argv[1:])
g=runpy.run_path(str(h/'implement-Codex.py'))
r=g['read'](q/'sources.json')
for k in ('base93','base95','terms96'):
    b=(q/f'arms/{k}.py').read_bytes()
    r['trials'][k]=dict(sha256=g['sha'](b),bytes=len(b),room=899999-len(b))
(q/'sources.json').write_text(json.dumps(r,sort_keys=True))
PY
cp "$q/sources.json" "$h/"
cp "$q/arms/"{v73,u72,u58,base,c,terms96}.py "$h/arms/"
M=winners/research/race57-59-claude-review
python3 -IB "$M/verify.py" --prepare "$q/review" > "$q/prepare.log" 2>&1
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py > "$q/store.log" 2>&1)
bash "$a/v84-plan/compare-Codex.sh" "$q" terms96 > "$q/broad.log" 2>&1
pids=()
for n in survival cross coastal;do
 p="$q/focus/$n";mkdir -p "$p/arms";cp "$q/arms/terms96.py" "$p/arms/"
 python3 -IB "$B96/studies-Codex.py" "$p" "$n" > "$q/$n.log" 2>&1 & pids+=("$!")
done
for k in 'refusal,journals,dialogue' 'contracts,terms,recipient,trace' 'medals,ribbons' 'garden,objects,edges' 'cancellation,continuation,slice,evidence,stages';do
 python3 -IB "$B96/studies-Codex.py" "$q" compare terms96 "$k" > "$q/$k.log" 2>&1 & pids+=("$!")
done
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
python3 -IB "$B96/studies-Codex.py" "$q" panels terms96
echo FOCUS_OK
p="$q/focus/retention"
mkdir -p "$p/arms";cp "$q/arms/"{terms96,base93}.py "$p/arms/"
for n in shops dialogue weaving fresh numbers;do
 python3 -IB "$B96/studies-Codex.py" "$p" retention "$n" > "$p/$n.log" 2>&1
done
bash "$a/v87-plan/run-edits-Codex.sh" "$p" terms96
python3 -IB "$a/v87-plan/fresh-edit-Codex.py" "$p" terms96
python3 -IB "$B96/studies-Codex.py" "$p" retention edits
for f in "$a/v94-plan"/retention-*.json*;do cmp "$f" "$p/${f##*/}";done
echo RETAINED_OK
(
pids=()
for jobs in 'build' 'team gates' 'stores contacts' 'supplies woodwork' 'histories' 'bookbinding darkroom';do
 bash "$a/v74-plan/retain-Codex.sh" "$h" terms96 $jobs > "$q/$jobs.log" 2>&1 & pids+=("$!")
done
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
cat "$h/ok";exit "$status"
)
mkdir -p "$q/history-driver"
sed 's@p=Path(.*@p=Path(sys.argv[3])@' "$a/v74-plan/history-Codex.py" > "$q/history-driver/history.py"
sed 's@"$P/controls-Codex.py"@forks/fork_2/analysis/v96-build/controls-Codex.py@' "$a/v59-plan/regression-Codex.sh" > "$q/history-driver/regression-Codex.sh"
python3 -IB "$q/history-driver/history.py" "$h" terms96 "$q/history-driver" > "$h/history.log" 2>&1 || { tail -18 "$h/history.log"; exit 1; }
cat "$h/history.log"
sed "s@^G=runpy.*@G=dict(pin=runpy.run_path('$B96/implement-Codex.py')['BASE'],build=runpy.run_path('$B96/studies-Codex.py')['frozen_source'])@;s@agent_v84.py@agent_v95.py@" "$a/v85-plan/recorded-Codex.py" > "$q/recorded.py"
python3 -IB "$q/recorded.py" "$h/arms/terms96.py" "${ARCHIVES:-../../local-runs}/fork2-v29-2026-12-17/paid" > "$h/recorded.json" 2>"$h/recorded.err" && echo recorded >> "$h/ok" || { tail "$h/recorded.err"; exit 1; }
python3 -IB "$B96/dependencies-Codex.py" "$h" "$ref" > "$h/dependencies.json" 2> "$h/dependencies.err" || { tail -14 "$h/dependencies.err"|cut -c1-172;exit 1; };echo dependencies >> "$h/ok"
python3 -IB "$B96/physical-Codex.py" "$q"
python3 -IB "$B96/physical-Codex.py" "$q" --mix > "$q/mix.log" 2>&1 || { tail -14 "$q/mix.log"|cut -c1-172;exit 1; };tail -2 "$q/mix.log" |cut -c1-140
python3 -IB "$a/v85-build/installed-Codex.py" "$h/features" > "$q/development.json"
python3 -IB "$B96/verify-Codex.py" "$q" "$ref"
