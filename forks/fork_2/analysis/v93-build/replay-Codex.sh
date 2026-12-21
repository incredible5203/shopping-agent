#!/usr/bin/env bash
# Run in a disposable checkout of this build with the original recordings and matching peer inventory.
set -euo pipefail
A=forks/fork_2/analysis
P=$A/v85-plan
D=$A/v93-plan
H=$A/v93-build
log=$(mktemp)
python3 -IB "$H/implement-Codex.py"
bash "$D/replay-Codex.sh" |tee "$log"
q=$(sed -n 's/^Run directory //p' "$log")
test -f "$q/checks-Codex.json"
cp "$log" "$q/check-plan.log"
python3 -IB "$H/execution-Codex.py" forks/fork_2/agent.py "$q/execution-Codex.json"
python3 -IB "$H/filters-Codex.py" "$q"
# The selected run already completed team, gates, recorded and scratch build.
p=$q/retained-guard93
printf 'recorded\n' >> "$p/ok"
bash "$A/v74-plan/retain-Codex.sh" "$p" guard93 stores histories contacts supplies dependencies bookbinding woodwork darkroom
python3 -IB "$A/v74-plan/history-Codex.py" "$p" guard93 > "$p/history.log" 2>&1
python3 -IB "$A/v85-build/installed-Codex.py" "$p/features" > "$q/development.json"
python3 -IB "$A/v92-plan/trials-Codex.py" "$q" terms92
sed 's@"$M/recorded-Codex.py"@"$root/../recorded-Codex.py"@' "$P/regress-Codex.sh" > "$q/regress-Codex.sh"
sed "s@^G=runpy.*@G=runpy.run_path('$A/v92-plan/trials-Codex.py')@;s/agent_v84.py/agent_v91.py/g" "$P/recorded-Codex.py" > "$q/recorded-Codex.py"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$P/checks-Codex.sh" | bash -s -- "$q" terms92
python3 -IB "$H/verify-Codex.py" "$q" "$q/retained-terms92" > "$q/validation.json"
cmp "$q/validation.json" "$H/validation-Codex.json"
