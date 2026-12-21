#!/usr/bin/env bash
# Additional checks on the final proposal. Keep peer inputs fixed during the run.
set -euo pipefail
A=forks/fork_2/analysis
E=$A/v88-plan
q=$1
arm=$2
case "$arm" in terms88|paired88|final88) ;; *) exit 2 ;; esac
p=$q/retained-$arm
mkdir -p "$p/arms"
cp "$q/sources.json" "$p/"
cp "$q/arms/"{v73,u72,u58,base,c,"$arm"}.py "$p/arms/"
sed "s@^G=runpy.*@G=runpy.run_path('$E/trials-Codex.py')@;s/agent_v84.py/agent_v87.py/g" "$A/v85-plan/recorded-Codex.py" > "$q/recorded-final.py"
pids=()
bash "$A/v74-plan/retain-Codex.sh" "$p" "$arm" team gates & pids+=("$!")
python3 -IB "$q/recorded-final.py" "$p/arms/$arm.py" "${ARCHIVES:-../../local-runs}/fork2-v29-2026-12-17/paid" > "$p/recorded.json" 2>"$p/recorded.err" & pids+=("$!")
if test -n "${3:-}";then
    python3 -IB "$A/v71-plan/peer-Codex.py" "$3" "$p/arms/$arm.py" > "$p/build.json" & pids+=("$!")
else
    bash "$A/v74-plan/retain-Codex.sh" "$p" "$arm" build & pids+=("$!")
fi
for k in "${pids[@]}";do wait "$k";done
