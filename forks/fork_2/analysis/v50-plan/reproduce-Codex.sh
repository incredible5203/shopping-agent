#!/usr/bin/env bash
# Run from private/oro. Only disposable trials and offline stores are used.
set -euo pipefail
A=forks/fork_2/analysis
T=$A/v50-plan
Q=$A/v47-plan
CK=$A/v36-plan/checks-Codex.py
archives=${ARCHIVES:-../../local-runs}
OUT=${1:-$(mktemp -d)}
mkdir -p "$OUT"
test -z "$(ls -A "$OUT")" || { echo 'Choose an empty directory' >&2; exit 1; }
K=$OUT/study
N=$OUT/final
MID=$OUT/middle
HELD=$OUT/held
mkdir -p "$K" "$N" "$MID" "$HELD"
J=$N/arms
M=$N/sources.json
printf 'Using %s for local trials and reports\n' "$OUT"
run(){
    local label=$1
    shift
    python3 -IB -X pycache_prefix="$OUT/cache" "$@" > "$OUT/$label.json" 2> "$OUT/$label.err"
    printf 'Completed %s\n' "$label"
}
run wide-sources "$T/trials-Codex.py" "$OUT/arms" ns
run wide-study "$T/trials-Codex.py" "$K/arms" ns --study
cp "$OUT/wide-sources.json" "$OUT/sources.json"
cp "$OUT/wide-study.json" "$K/sources.json"
run wide-focused "$T/compare-Codex.py" "$OUT" amounts,limits,extra_limits,installed all
run wide-entry "$T/entry-Codex.py" "$OUT"
run wide-alternatives "$T/contrast-Codex.py" "$K"
run wide-pilot "$T/compare-Codex.py" "$K" amounts,extra_limits all
run wide-matrix "$CK" matrix "$OUT/arms" "$OUT/sources.json" base,u49,room,n,s,ns 4 "$archives/fork2-v26-2026-12-17/paid"

run mid-sources "$T/trials-Codex.py" "$MID/arms" bs
cp "$OUT/mid-sources.json" "$MID/sources.json"
run mid-focused "$T/compare-Codex.py" "$MID" amounts,limits,extra_limits,installed all
run mid-contrast "$T/contrast-Codex.py" "$MID"
run mid-entry "$T/entry-Codex.py" "$MID"
run mid-replies "$T/replies-Codex.py" "$MID"
run mid-matrix "$CK" matrix "$MID/arms" "$MID/sources.json" base,u49,room,b,s,bs 4 "$archives/fork2-v26-2026-12-17/paid"

run held-sources "$T/trials-Codex.py" "$HELD/arms" dh
cp "$OUT/held-sources.json" "$HELD/sources.json"
run held-focused "$T/compare-Codex.py" "$HELD" amounts,limits,extra_limits,installed all
run held-replies "$T/replies-Codex.py" "$HELD" --cross
run held-entry "$T/entry-Codex.py" "$HELD"
run held-contact "$T/contact-Codex.py" "$HELD"
run held-duty "$T/contact-Codex.py" "$HELD" --duty
cp "$OUT/held-entry.json" "$HELD/entry.json"
cp "$OUT/held-replies.json" "$HELD/replies.json"
run final/sources "$T/trials-Codex.py" "$J" gp
run final/clauses "$T/clauses-Codex.py" "$N"
run final/contact "$T/contact-Codex.py" "$N"
run final/duty "$T/contact-Codex.py" "$N" --duty
run final/entry "$T/entry-Codex.py" "$N"
run final/replies "$T/replies-Codex.py" "$N" --cross
run final/focused "$T/compare-Codex.py" "$N" amounts,limits,extra_limits,installed all
run final/contrast "$T/contrast-Codex.py" "$N"
run final/previous "$T/compare-Codex.py" "$N" store,trace,fresh,delivery,extra,product,boundary all
run final/dispatch "$T/compare-Codex.py" "$N" independent,new,delay,entry,additional,opening,challenge all
for panel in prior fresh preference rechecked;do
    run "final/$panel" "$T/history-Codex.py" "$J" "$M" "$panel"
done
cp "$OUT/wide-entry.json" "$OUT/entry.json"
cp "$OUT/mid-entry.json" "$MID/entry.json"
cp "$OUT/mid-replies.json" "$MID/replies.json"
run held-route "$T/route-Codex.py" "$OUT" "$MID" "$HELD"
run final/route "$T/route-Codex.py" "$OUT" "$MID" "$N"
run final/links "$T/paths-Codex.py" "$N" --map
run final/trace "$T/paths-Codex.py" "$N"
run final/transfer "$Q/transfer-Codex.py" "$J/gp.py" "$M" "$Q/extract-Codex.json" "$Q/proof-Codex.json"
run final/separate "$T/separate-Codex.py" "$N"
run final/matrix "$CK" matrix "$J" "$M" base,u49,room,g,p,gp 4 "$archives/fork2-v26-2026-12-17/paid"
bash "$T/archives-Codex.sh" "$N"
run final/build "$CK" build "$J" "$M"
run final/gates "$A/v28-plan/gates-Codex.py" "$J/gp.py" "$N/gates-work" "$archives/fork2-v24-2026-12-17/paid"
run final/audit "$T/audit-Codex.py"
for path in "$T"/*-Codex.json;do
    name=$(basename "$path" -Codex.json)
    folder="$N"
    if [[ "$name" == wide-* || "$name" == mid-* || "$name" == held-* ]];then folder=$OUT;fi
    cmp "$folder/$name.json" "$path"
done
if python3 -IB "$T/audit-Codex.py" --release >"$N/blocked.json" 2>"$N/blocked.err";then exit 1;fi
grep -Fx 'Residual authorization failures. Do not recommend submission.' "$N/blocked.err"
cmp "$N/blocked.json" "$T/audit-Codex.json"
echo 'Verified the local development decision and release hold.'
