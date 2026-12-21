#!/usr/bin/env bash
# Run from private/oro using CPython 3.12.15. Regenerate only in a separate study checkout.
set -euo pipefail
J=forks/fork_2/analysis/v97-plan
run_study() { python3 -IB "$J/$1-Codex.py" "${@:2}"; }
python3 -IB "$J/../v96-build/verify-Codex.py" --frozen
if [[ ${1:-} == --check ]]; then
  run_study profile --check
  run_study index --check
  run_study verify
  exit
fi
[[ ${1:-} == --regenerate ]] || { echo "Use --check or --regenerate" >&2; exit 2; }
q=$(mktemp -d)
echo "Study files in $q"
collect_files() {
  local suffix
  for suffix in json json.xz; do
    cp "${2:-$q}/$1.$suffix" "$J/$1-Codex.$suffix"
  done
}
run_study residual
run_study profile
run_study index
run_study trials "$q"
for name in quantity challenge recovery screen waivers; do
  run_study "$name" "$q"
  collect_files "$name"
done
run_study order "$q"
run_study decision "$q"
collect_files window
run_study screen "$q" --window
collect_files joint
for name in challenge recovery; do
  run_study "$name" "$q" --window
  collect_files "$name-joint"
done
run_study order "$q" --window
run_study language "$q"
collect_files language "$q/language"
run_study cross "$q"
collect_files cross
run_study verify --record
