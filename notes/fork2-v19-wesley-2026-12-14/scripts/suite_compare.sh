#!/bin/bash
# Compare the outputs of fork_2's build suite for two agent files, check by check.
# The suite (forks/fork_2/analysis/v14-candidates/full_suite.sh NAME AGENT_PATH OUTDIR) writes OUTDIR/NAME.CHECK.out for
# each of its 46 checks, with the exit status as the last line. Run it once for each agent with the same OUTDIR,
# then this script. A check counts as identical when the two files are equal once each agent's own path is masked.
# One line a check, in the form of the builder's earlier records (analysis/v17-build/out/suite_v16_v17.txt).
# usage: suite_compare.sh NAME_A AGENT_PATH_A NAME_B AGENT_PATH_B OUTDIR
set -u
A=$1; PA=$(realpath "$2"); B=$3; PB=$(realpath "$4"); OUT=$(realpath "$5")
same=0; diff=0; missing=0
for f in "$OUT/$A".*.out; do
  c=$(basename "$f" .out); c=${c#"$A".}
  g="$OUT/$B.$c.out"
  if [ ! -f "$g" ]; then printf '%-22s MISSING for %s\n' "$c" "$B"; missing=$((missing+1)); continue; fi
  last=$(grep -v '^exit ' "$g" | grep -v '^$' | tail -1 | cut -c1-110)
  if cmp -s <(sed "s#$PA#AGENT#g" "$f") <(sed "s#$PB#AGENT#g" "$g"); then s=identical; same=$((same+1)); else s=DIFFERENT; diff=$((diff+1)); fi
  printf '%-22s %s | %s: %s [%s]\n' "$c" "$s" "$B" "$last" "$(tail -1 "$g")"
done
echo "checks: $((same+diff+missing)); identical $same; different $diff; missing $missing"
