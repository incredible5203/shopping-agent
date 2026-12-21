#!/usr/bin/env bash
# Additional checks on the final proposal. Keep peer inputs fixed during the run.
set -euo pipefail
A=forks/fork_2/analysis
E=$A/v87-plan
q=$1
p=$q/retained-verified
mkdir -p "$p/arms"
cp "$q/sources.json" "$p/"
cp "$q/arms/"{v73,u72,u58,base,c,verified}.py "$p/arms/"
sed "s@^G=runpy.*@G=runpy.run_path('$E/trials-Codex.py')@;s/agent_v84.py/agent_v86.py/g" "$A/v85-plan/recorded-Codex.py" > "$q/recorded-final.py"
pids=()
bash "$A/v74-plan/retain-Codex.sh" "$p" verified team gates & pids+=("$!")
python3 -IB "$q/recorded-final.py" "$p/arms/verified.py" "${ARCHIVES:-../../local-runs}/fork2-v29-2026-12-17/paid" > "$p/recorded.json" 2>"$p/recorded.err" & pids+=("$!")
if test -n "${2:-}";then
    python3 -IB "$A/v71-plan/peer-Codex.py" "$2" "$p/arms/verified.py" > "$p/build.json" & pids+=("$!")
else
    bash "$A/v74-plan/retain-Codex.sh" "$p" verified build & pids+=("$!")
fi
for k in "${pids[@]}";do wait "$k";done
