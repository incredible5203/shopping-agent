#!/usr/bin/env bash
# The previous replay validates against its own source generator. Supply the new generator.
set -euo pipefail
q=$1
p=forks/fork_2/analysis/v85-plan
d=forks/fork_2/analysis/v85-reassessment
sed "s@^G=runpy.*@G=runpy.run_path('$d/trials-Codex.py')\nG['pin']=G['T']['pin']@" "$p/recorded-Codex.py" > "$q/recorded-Codex.py"
sed 's@"$M/recorded-Codex.py"@"$root/../recorded-Codex.py"@' "$p/regress-Codex.sh" > "$q/regress-Codex.sh"
sed 's@"$P/regress-Codex.sh"@"$q/regress-Codex.sh"@' "$p/checks-Codex.sh" | bash -s -- "$q" "$2"
