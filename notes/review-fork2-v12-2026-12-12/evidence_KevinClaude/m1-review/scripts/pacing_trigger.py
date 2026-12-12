"""What triggers pacing inside pacing-persona tasks: width or the number of subjects named?
Visible subjects = item-matched points + decoys (decoys visible only where the no-subject pool is no-preference)."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import persona_mix as PM
import stacked as ST
for race in (49, 50, 51):
    runs, tasks = ST.prepare(race)
    pers = PM.persona_of(runs)
    D = collections.defaultdict(lambda: [0, 0])
    for r in runs:
        task = tasks[r['task']]
        p = pers.get(r['task'], ('nopref', False))
        if not p[1]:
            continue
        for asks, (kind, props) in zip(r['asks'], r['rc']):
            f = ST.flat(asks)
            if not f:
                continue
            st = [ST.status(task, q, iw) for q, iw in f]
            nsub = st.count('point') + st.count('decoy')
            w = 'single' if len(f) == 1 else ('2' if len(f) == 2 else '3+')
            k = (task['shape'], p[0], w, min(nsub, 2))
            D[k][0] += 1
            D[k][1] += kind == 'pacing'
    print(f'== race {race}: pacing-persona tasks, share of replies that are pacing, by width and visible subjects named (2 = 2+)')
    for k in sorted(D):
        n, pc = D[k]
        if n >= 8:
            print(f'   {k[0]:8s} {k[1]:8s} width {k[2]:6s} subjects {k[3]}  n={n:4d}  pacing {pc / n:.0%}')
