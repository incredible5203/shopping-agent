"""Claim B numbers: several-item tasks, confused pool, no pacing persona: a stacked question naming exactly one
item-matched point; share answered by the number of properties listed before the point."""
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-3/scripts')
import vlib as V
PACE_MIN = int(sys.argv[1]) if len(sys.argv) > 1 else 3
for race in (49, 50, 51):
    runs, by, shp, sp = V.build(race)
    tasks = V.task_table(runs, by, shp)
    D = collections.defaultdict(lambda: [0, 0])
    tasks_seen = collections.defaultdict(set)
    for r in runs:
        task = tasks[r['task']]
        if task['shape'] != 'several':
            continue
        pacing = task['pacing_n'] >= PACE_MIN
        for asks, ce in zip(r['asks'], r['cls']):
            if len(asks) < 2:
                continue
            st = [V.status(task, p, iw) for p, iw in asks]
            pts = [i for i, (s, h) in enumerate(st) if s == 'point']
            if len(pts) != 1:
                continue
            j = pts[0]
            ok = V.answered(ce, st[j][1])
            k = (task['pool'], 'pacing' if pacing else 'no pacing', min(j, 3))
            D[k][0] += 1; D[k][1] += ok
            tasks_seen[k].add(r['task'])
    print(f'== race {race} (pacing persona = >= {PACE_MIN} pacing replies)')
    for k in sorted(D):
        n, ok = D[k]
        print(f'   {k[0]:8s} {k[1]:9s} before={str(k[2]) + ("+" if k[2] == 3 else ""):3s} n={n:5d} tasks={len(tasks_seen[k]):3d} answered {ok / n:.0%}')
