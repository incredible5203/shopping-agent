"""(F) Reply class when an item-matched point listed later in a stacked several-item question is NOT answered
(capture by earlier properties), by task persona. Shows what reply a faithful M1 must give a non-revealed point."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-7/scripts')
import base as B
for race in (49, 50, 51):
    runs, by, tasks = B.load(race)
    C = collections.defaultdict(collections.Counter)
    for r in runs:
        task = tasks[r['task']]
        if not task['several']:
            continue
        persona = 'pacing' if task['pace_runs'] >= 2 else 'no pacing'
        for asks, (kind, props) in zip(r['asks'], r['rc']):
            if len(asks) < 2:
                continue
            st = [B.status(task, p, iw) for p, iw in asks]
            if st.count('point') != 1:
                continue
            j = st.index('point')
            pos = 'first' if j == 0 else 'later'
            ok = B.answered(kind, props, asks[j][0])
            C[(persona, pos)]['point answered' if ok else 'not answered: ' + kind] += 1
    print(f'===== race {race}: one-point stacked several-item questions')
    for k in sorted(C):
        c = C[k]; n = sum(c.values())
        print(f'   {k[0]:9s} point {k[1]:5s} n={n:5d}  ' + ', '.join(f'{a} {b / n:.0%}' for a, b in c.most_common(5)))
