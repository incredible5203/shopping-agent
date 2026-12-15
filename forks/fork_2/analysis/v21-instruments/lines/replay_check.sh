#!/bin/bash
# The checks of fork_3's request, section 3, for several_lines and unit_counts: recorded replica episodes replayed through
# the replica as committed (HEAD) and as changed (the working tree), with the fork_3 session's own script, compared
# episode by episode: fork_3's J3 + J4 runs of v3, v4 and v5 (459 episodes), and fork_2's P1, P2 and v21 cell runs
# (the event cells included).
# usage: replay_check.sh SCRATCH_DIR
set -u
ROOT=/work/_tensor/oro/private/oro
S=$1; rm -rf $S/head; mkdir -p $S/head
SCRIPT=$ROOT/notes/fork-diagnostics-2026-12-15/scripts/replica-i3-default-replay-anthony.py
LR=/work/_tensor/oro/local-runs
(cd $ROOT && git archive HEAD tests forks/fork_1 notes/qualifying-replica | tar -x -C $S/head)
DIRS3=""
for r in A B C D K2 K3 K4 K5; do
  for v in f3v3 f3v4; do for base in $LR/kevin-2026-12-15/j34v3 $LR/anthony-2026-12-15/f3v4; do [ -d $base/$r-$v-s0 ] && DIRS3="$DIRS3 $base/$r-$v-s0"; done; done
  [ -d $LR/anthony-2026-12-15/f3v5/$r-f3v5-s0 ] && DIRS3="$DIRS3 $LR/anthony-2026-12-15/f3v5/$r-f3v5-s0"
done
A=$LR/anthony-2026-12-15
DIRS2=$(ls -d $A/p1/*-s? $A/p2/*-s? $A/v21-p2/*-s? $A/v21-events/*-s? $A/v21-events-g/*-s?)
for tree in head work; do
  T=$([ $tree = head ] && echo $S/head || echo $ROOT)
  python3 -I -B $SCRIPT $T $S/fork3_$tree.json $DIRS3
  python3 -I -B $SCRIPT $T $S/fork2_$tree.json $DIRS2
done
python3 -I -B - $S <<'PY'
import json, sys
s = sys.argv[1]
for name in ('fork3', 'fork2'):
    a, b = (json.load(open(f'{s}/{name}_{t}.json')) for t in ('head', 'work'))
    same = sum(1 for k in a if k in b and a[k]['digest'] == b[k]['digest'])
    errs = sum(1 for v in b.values() if v['error'])
    print(f'{name}: episodes {len(a)}; identical under the changed replica {same}; differ {len(a) - same}; setup errors {errs}')
PY
