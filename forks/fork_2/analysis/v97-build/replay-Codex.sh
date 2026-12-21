#!/usr/bin/env bash
# From private/oro in a clean v97 checkout with the v96 retained study and local archives.
set -euo pipefail
F=forks/fork_2
a=$F/analysis
B97=$a/v97-build
if test "${1:-}" = --check;then
  python3 -IB "$B97/verify-Codex.py" --frozen
  exit
fi
ref=${1:?Supply the v96 retained-terms96 directory with its complete observations}
q=$(mktemp -d)
h=$q/retained-pair97
echo "Replay in $q"
mkdir -p "$h/arms"
python3 -IB "$a/v85-plan/trials-Codex.py" "$q" --archive
python3 -IB "$a/v74-plan/prepare-Codex.py" "$q"
python3 -IB "$B97/implement-Codex.py" "$q"
cp "$F/agent_v96.py" "$q/arms/base96.py"
cp "$F/agent_v93.py" "$q/arms/base93.py"
python3 -IB - "$q" "$B97" <<'PY'
import sys,json,runpy
from pathlib import Path
q,h=map(Path,sys.argv[1:])
g=runpy.run_path(str(h/'implement-Codex.py'))
r=g['read'](q/'sources.json')
for k in ('base93','base96','pair97'):
    b=(q/f'arms/{k}.py').read_bytes()
    r['trials'][k]=dict(sha256=g['sha'](b),bytes=len(b),room=899999-len(b))
(q/'sources.json').write_text(json.dumps(r,sort_keys=True))
PY
cp "$q/sources.json" "$h/"
cp "$q/arms/"{v73,u72,u58,base,c,pair97}.py "$h/arms/"
M=winners/research/race57-59-claude-review
python3 -IB "$M/verify.py" --prepare "$q/review" > "$q/prepare.log" 2>&1
(cd "$q/review/problem_pack" && python3 -IB test_simstore.py > "$q/store.log" 2>&1)
bash "$a/v84-plan/compare-Codex.sh" "$q" pair97 > "$q/broad.log" 2>&1
bash "$B97/focus-Codex.sh" "$q"
python3 -IB "$B97/transfer-Codex.py" "$q/focus" "$ref/../focus"
python3 -IB "$B97/interval-Codex.py" "$q"
(
pids=()
for jobs in 'build' 'team gates' 'stores contacts' 'supplies woodwork' 'histories' 'bookbinding darkroom';do
 bash "$a/v74-plan/retain-Codex.sh" "$h" pair97 $jobs > "$q/$jobs.log" 2>&1 & pids+=("$!")
done
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
cat "$h/ok";exit "$status"
)
mkdir -p "$q/history-driver"
sed 's@p=Path(.*@p=Path(sys.argv[3])@' "$a/v74-plan/history-Codex.py" > "$q/history-driver/history.py"
sed 's@"$P/controls-Codex.py"@forks/fork_2/analysis/v97-build/controls-Codex.py@' "$a/v59-plan/regression-Codex.sh" > "$q/history-driver/regression-Codex.sh"
python3 -IB "$q/history-driver/history.py" "$h" pair97 "$q/history-driver" > "$h/history.log" 2>&1 || { tail -18 "$h/history.log"; exit 1; }
cat "$h/history.log"
sed "s@^G=runpy.*@G=dict(pin=runpy.run_path('$B97/implement-Codex.py')['BASE'],build=runpy.run_path('$B97/studies-Codex.py')['frozen_source'])@;s@agent_v84.py@agent_v96.py@" "$a/v85-plan/recorded-Codex.py" > "$q/recorded.py"
python3 -IB "$q/recorded.py" "$h/arms/pair97.py" "${ARCHIVES:-../../local-runs}/fork2-v29-2026-12-17/paid" > "$h/recorded.json" 2>"$h/recorded.err" && echo recorded >> "$h/ok" || { tail "$h/recorded.err"; exit 1; }
python3 -IB "$B97/dependencies-Codex.py" "$h" "$ref" > "$h/dependencies.json" 2> "$h/dependencies.err" || { tail -14 "$h/dependencies.err"|cut -c1-172;exit 1; };echo dependencies >> "$h/ok"
python3 -IB "$B97/physical-Codex.py" "$q"
python3 -IB "$B97/authority-Codex.py" "$q"
python3 -IB "$B97/physical-Codex.py" "$q" --mix > "$q/mix.log" 2>&1 || { tail -14 "$q/mix.log"|cut -c1-172;exit 1; };tail -2 "$q/mix.log" |cut -c1-140
python3 -IB "$a/v85-build/installed-Codex.py" "$h/features" > "$q/development.json"
python3 -IB "$B97/verify-Codex.py" "$q" "$ref"
