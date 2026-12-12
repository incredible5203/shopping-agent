"""(D) Where the two dialects differ: questions naming 2+ subjects. And what triggers the race's pacing reply in
several-item tasks: the number of properties (width) or the number of subjects (points) named?
Persona: a task is 'pacing' when pacing replies occur in >= 2 of its runs."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-7/scripts')
import base as B

for race in (49, 50, 51):
    runs, by, tasks = B.load(race)
    W = collections.defaultdict(collections.Counter)
    TWO = collections.defaultdict(collections.Counter)
    ntask = collections.Counter()
    for t, task in tasks.items():
        if task['several']:
            ntask['pacing' if task['pace_runs'] >= 2 else 'no pacing'] += 1
    for r in runs:
        task = tasks[r['task']]
        if not task['several']:
            continue
        persona = 'pacing' if task['pace_runs'] >= 2 else 'no pacing'
        for asks, (kind, props) in zip(r['asks'], r['rc']):
            if not asks:
                continue
            st = [B.status(task, p, iw) for p, iw in asks]
            npt = st.count('point')
            width = '1' if len(asks) == 1 else '2' if len(asks) == 2 else '3+'
            W[(persona, width, min(npt, 2))]['pacing' if kind == 'pacing' else 'other'] += 1
            if npt >= 2:
                first = st.index('point')
                if kind == 'requirement':
                    hits = [k for k, (p, _) in enumerate(asks) if st[k] == 'point' and B.answered(kind, props, p)]
                    res = 'first-listed point answered' if hits and hits[0] == first else 'a later point answered' if hits else 'other requirement'
                else:
                    res = kind
                TWO[persona][res] += 1
    print(f'===== race {race}: several-item tasks by persona {dict(ntask)}')
    print('   pacing share by persona, width, item-matched points named (2 = 2+):')
    for k in sorted(W):
        c = W[k]; n = sum(c.values())
        if n >= 15:
            print(f'     {k[0]:9s} width {k[1]:2s} points {k[2]}  n={n:5d}  pacing {c["pacing"] / n:4.0%}')
    print('   questions naming 2+ item-matched points:')
    for p, c in TWO.items():
        n = sum(c.values())
        print(f'     {p:9s} n={n:4d}  ' + ', '.join(f'{a} {b}' for a, b in c.most_common()))
