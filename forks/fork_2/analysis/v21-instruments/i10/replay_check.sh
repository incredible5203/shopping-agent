#!/bin/bash
# I10's checks 2 and 3 (the notice, section 1): recorded replica episodes replayed through the replica as committed
# (HEAD) and as changed (the working tree), with the fork_3 session's own script
# (notes/fork-diagnostics-2026-12-15/scripts/replica-i3-default-replay-anthony.py), compared episode by episode.
#   2. fork_3 v3's and v4's J3 + J4 runs (the 306 episodes of the I3 check);
#   3. fork_2's P1 and P2 cell runs.
# usage: replay_check.sh SCRATCH_DIR     (writes HEAD's copy and the digests there; prints the comparison)
set -u
ROOT=/work/_tensor/oro/private/oro
S=$1; mkdir -p $S/head
SCRIPT=$ROOT/notes/fork-diagnostics-2026-12-15/scripts/replica-i3-default-replay-anthony.py
LR=/work/_tensor/oro/local-runs
(cd $ROOT && git archive HEAD tests forks/fork_1 notes/qualifying-replica | tar -x -C $S/head)
RUNS3=$(awk '/^[A-Z][A-Za-z0-9]*-f3v[34]-s[0-9]\//{split($1,a,"/"); print a[1]}' $ROOT/forks/fork_2/analysis/v20-prep/i3/default_replay_fork3_after_fix.out | sort -u)
DIRS3=""
for r in $RUNS3; do
  for base in $LR/kevin-2026-12-15/j34v3 $LR/anthony-2026-12-15/f3v4; do [ -d $base/$r ] && DIRS3="$DIRS3 $base/$r"; done
done
DIRS2=$(ls -d $LR/anthony-2026-12-15/p1/*-s? $LR/anthony-2026-12-15/p2/*-s?)
for tree in head work; do
  T=$([ $tree = head ] && echo $S/head || echo $ROOT)
  python3 -I -B $SCRIPT $T $S/fork3_$tree.json $DIRS3
  python3 -I -B $SCRIPT $T $S/fork2_$tree.json $DIRS2
done
python3 -I -B - $S <<'EOF'
import json, sys
s = sys.argv[1]
for name in ('fork3', 'fork2'):
    a, b = (json.load(open(f'{s}/{name}_{t}.json')) for t in ('head', 'work'))
    same = sum(1 for k in a if k in b and a[k]['digest'] == b[k]['digest'])
    errs = sum(1 for v in b.values() if v['error'])
    print(f'{name}: episodes {len(a)}; identical under the changed replica {same}; differ {len(a) - same}; setup errors {errs}')
EOF
