#!/usr/bin/env bash
# Run in the frozen checkout from private/oro, with local recordings and the v94 retained reference.
set -euo pipefail
F=forks/fork_2
a=$F/analysis
P=$a/v85-plan
B=$a/v85-build
E=$a/v87-plan
B95=$a/v95-build
J95=$a/v95-plan
J94=$a/v94-plan
M=winners/research/race57-59-claude-review
python3 -IB "$B95/verify-Codex.py" --frozen
if test "${1:-}" = --check;then exit;fi
z95=$(mktemp -d)
c95=$z95/retained-proof95
echo "Replay directory $z95"
python3 -IB "$P/trials-Codex.py" "$z95" --archive
python3 -IB "$a/v74-plan/prepare-Codex.py" "$z95"
python3 -IB - "$B95" "$z95" <<'PY'
from pathlib import Path
import runpy,sys,json
a,q=map(Path,sys.argv[1:])
g=runpy.run_path(str(a/'implement-Codex.py'))
variants=runpy.run_path(str(a/'veto-Codex.py'))['variants']
records=g['read'](q/'sources.json')
for k,b in dict(variants(g['intermediate']()),base93=(g['F']/'agent_v93.py').read_bytes(),bound95=g['assemble']()).items():
    (q/f'arms/{k}.py').write_bytes(b)
    records['trials'][k]=dict(sha256=g['sha'](b),bytes=len(b),room=899999-len(b))
(q/'sources.json').write_text(json.dumps(records,sort_keys=True))
PY
python3 -IB "$B95/implement-Codex.py" "$z95"
python3 -IB "$B95/veto-Codex.py" "$z95"
python3 -IB "$B95/cards-Codex.py" "$z95"
mkdir "$z95/initial" "$z95/replay" "$z95/replay/arms"
ln -s "$z95/arms" "$z95/initial/arms"
python3 -IB "$B95/beacon-Codex.py" "$z95/initial" --initial
python3 -IB "$B95/beacon-Codex.py" "$z95"
python3 -IB "$B95/repeat-Codex.py" "$z95/replay"
python3 -IB "$B95/phase-Codex.py" "$z95"
python3 -IB "$B95/phase-Codex.py" "$z95" --rescore
python3 -IB "$B95/phase-Codex.py" "$z95" --time
cmp "$z95/replay/repeat.json" "$B95/repeat-Codex.json"
cmp "$z95/phase.json" "$B95/phase-Codex.json"
cmp "$z95/changes.json.xz" "$B95/changes-Codex.json.xz"
cmp "$z95/probe-details.json" "$B95/probes-Codex.json"
python3 -IB "$B95/deltas-Codex.py" --check
for ext in json json.xz;do
    cmp "$z95/initial/beacon.$ext" "$B95/initial-Codex.$ext"
    for n in beacon veto cards;do cmp "$z95/$n.$ext" "$B95/$n-Codex.$ext";done
done
python3 -IB "$M/verify.py" --prepare "$z95/review" > "$z95/prepare.log" 2>&1
(cd "$z95/review/problem_pack" && python3 -IB test_simstore.py > "$z95/store.log" 2>&1)
bash "$a/v84-plan/compare-Codex.sh" "$z95" proof95 > "$z95/broad.log" 2>&1
tail -1 "$z95/store.log";date -u
pids=()
for n in survival cross coastal;do
 p="$z95/focus/$n";mkdir -p "$p/arms";cp "$z95/arms/proof95.py" "$p/arms/"
 python3 -IB "$B95/studies-Codex.py" "$p" "$n" > "$z95/$n.log" 2>&1 & pids+=("$!")
done
for k in 'refusal,journals,dialogue' 'contracts,terms,recipient,trace' 'medals,ribbons' 'garden,objects,edges' 'cancellation,continuation,slice,evidence,stages';do
 python3 -IB "$B95/studies-Codex.py" "$z95" compare proof95 "$k" > "$z95/$k.log" 2>&1 & pids+=("$!")
done
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
test "$status" = 0
python3 -IB "$B95/studies-Codex.py" "$z95" panels proof95
p="$z95/focus/retention"
mkdir -p "$p/arms";cp "$z95/arms/"{proof95,base93}.py "$p/arms/"
for n in shops dialogue weaving fresh numbers;do
 python3 -IB "$B95/studies-Codex.py" "$p" retention "$n" > "$p/$n.log" 2>&1
done
bash "$E/run-edits-Codex.sh" "$p" proof95
python3 -IB "$E/fresh-edit-Codex.py" "$p" proof95
python3 -IB "$B95/studies-Codex.py" "$p" retention edits
for f in "$J94"/retention-*.json*;do cmp "$f" "$p/${f##*/}";done
mkdir -p "$c95/arms"
cp "$z95/sources.json" "$c95/"
cp "$z95/arms/"{v73,u72,u58,base,c,proof95}.py "$c95/arms/"
(
p=$c95; arm=proof95
sed "s@^G=runpy.*@G=runpy.run_path('$J95/decision-Codex.py'); G=dict(G,base=G['T']['base'],pin=G['T']['pin'],build=runpy.run_path('$B95/studies-Codex.py')['frozen_source'])@;s@^    raw=.*@    raw=G['base']@" "$P/recorded-Codex.py" > "$z95/recorded.py"
pids=()
for jobs in 'build' 'team gates' 'stores contacts' 'supplies woodwork' 'histories' 'bookbinding darkroom';do
 bash "$a/v74-plan/retain-Codex.sh" "$p" "$arm" $jobs > "$z95/$jobs.log" 2>&1 & pids+=("$!")
done
mkdir -p "$z95/history-driver"
sed 's@p=Path(.*@p=Path(sys.argv[3])@' "$a/v74-plan/history-Codex.py" > "$z95/history-driver/history.py"
sed 's@"$P/controls-Codex.py"@forks/fork_2/analysis/v95-build/controls-Codex.py@' "$a/v59-plan/regression-Codex.sh" > "$z95/history-driver/regression-Codex.sh"
python3 -IB "$z95/history-driver/history.py" "$p" "$arm" "$z95/history-driver" > "$p/history.log" 2>&1 & pids+=("$!")
( python3 -IB "$z95/recorded.py" "$p/arms/$arm.py" "${ARCHIVES:-../../local-runs}/fork2-v29-2026-12-17/paid" > "$p/recorded.json" 2>"$p/recorded.err" && echo recorded >> "$p/ok" ) & pids+=("$!")
status=0
for id in "${pids[@]}";do wait "$id" || status=1;done
cat "$p/ok";tail -5 "$p/history.log";exit "$status"
)
python3 -IB "$B/installed-Codex.py" "$c95/features" > "$z95/development.json"
if test -n "${LINKED94_CONTROL:-}";then
    ref=$LINKED94_CONTROL
else
    ref=$z95/retained-linked94
    python3 -IB "$a/v94-dependencies/trials-Codex.py" "$z95" > "$z95/sources-Codex.json"
    bash "$a/v94-dependencies/selected-Codex.sh" "$z95" linked94 "$c95/features"
    echo recorded >> "$ref/ok"
    echo build >> "$ref/ok"
    bash "$a/v74-plan/retain-Codex.sh" "$ref" linked94 stores histories contacts supplies dependencies bookbinding woodwork darkroom
    python3 -IB "$a/v74-plan/history-Codex.py" "$ref" linked94 > "$ref/history.log" 2>&1
fi
python3 -IB "$B95/dependencies-Codex.py" "$c95" "$ref" > "$c95/dependencies.json"
echo dependencies >> "$c95/ok"
python3 -IB "$B95/verify-Codex.py" "$z95" "$ref" > "$z95/validation.json"
cmp "$z95/validation.json" "$B95/validation-Codex.json"
