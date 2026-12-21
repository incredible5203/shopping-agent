#!/usr/bin/env bash
# Run in a disposable checkout of this build with the same peer inventory and local recordings.
set -euo pipefail
A=forks/fork_2/analysis
D=$A/v94-dependencies
H=$A/v94-build
python3 -IB "$H/implement-Codex.py"
log=$(mktemp)
# The aggregate count of warm category lookups depends on set iteration order.
sed '/case "$k" in/a\      trace) python3 -IB "$H/ordering-Codex.py" "$q"; continue ;;' "$D/replay-Codex.sh" | H="$H" bash | tee "$log"
q=$(sed -n 's/^Run directory //p' "$log")
test -f "$q/checks-Codex.json"
mkdir "$q/repeat"
ln -s "$q/arms" "$q/repeat/arms"
python3 -IB "$D/timing-Codex.py" "$q/repeat"
for study in nursery scheduled;do
    python3 -IB "$H/$study-Codex.py" "$q"
done
for study in execution edges;do
    python3 -IB "$H/$study-Codex.py" forks/fork_2/agent.py "$q/$study-Codex.json"
done
p=$q/retained-linked94
echo recorded >> "$p/ok"
bash "$A/v74-plan/retain-Codex.sh" "$p" linked94 stores histories contacts supplies dependencies bookbinding woodwork darkroom
python3 -IB "$A/v74-plan/history-Codex.py" "$p" linked94 > "$p/history.log" 2>&1
python3 -IB "$A/v85-build/installed-Codex.py" "$p/features" > "$q/development.json"
if test -n "${GUARD93_CONTROL:-}";then
    ref=$GUARD93_CONTROL
else
    python3 -IB "$A/v93-plan/trials-Codex.py" "$q" guard93
    sed 's@"$M/recorded-Codex.py"@"$root/../recorded-Codex.py"@' "$A/v85-plan/regress-Codex.sh" > "$q/regress-Codex.sh"
    sed "s@^G=runpy.*@G=runpy.run_path('$A/v93-plan/trials-Codex.py')@;s/agent_v84.py/agent_v92.py/g" "$A/v85-plan/recorded-Codex.py" > "$q/recorded-Codex.py"
    sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$A/v85-plan/checks-Codex.sh" | bash -s -- "$q" guard93
    ref=$q/retained-guard93
fi
python3 -IB "$H/verify-Codex.py" "$q" "$ref" > "$q/validation.json"
cmp "$q/validation.json" "$H/validation-Codex.json"
