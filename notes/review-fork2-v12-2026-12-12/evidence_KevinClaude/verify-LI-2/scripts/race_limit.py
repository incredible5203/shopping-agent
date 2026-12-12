# How many runs of the field reach each task's field max step count (a limit is reached by many runs; a stray long
# run is not a limit). Also the share of several-item tasks by band, defined as tasks whose placed orders mostly have
# two or more lines (independent rule: from order lines in feedback).
import gzip, json, pickle, collections
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-2/race_runs.pkl', 'rb'))
for race in ('r50', 'r51'):
    runs, fb = D[race]
    tasks = collections.defaultdict(list)
    for r in runs:
        tasks[r['task']].append(r)
    rows = []
    for t, g in tasks.items():
        m = max(r['steps'] or 0 for r in g)
        n_at = sum(1 for r in g if r['steps'] == m)
        n_near = sum(1 for r in g if r['steps'] and r['steps'] >= m - 1)
        rows.append((m, n_at, n_near, len(g)))
    print('==', race)
    for lo, hi in ((0, 40), (40, 60), (60, 81), (81, 200)):
        sel = [x for x in rows if lo <= x[0] < hi]
        if sel:
            print(f'  field max in [{lo},{hi}): tasks {len(sel)}; runs at max per task median {sorted(x[1] for x in sel)[len(sel)//2]}, '
                  f'min {min(x[1] for x in sel)}, max {max(x[1] for x in sel)}; runs per task {sel[0][3]}')
    print('  tasks with only one run at the field max:', sum(1 for x in rows if x[1] == 1), 'of', len(rows),
          '; of those with max > 80:', sum(1 for x in rows if x[1] == 1 and x[0] > 80), 'of', sum(1 for x in rows if x[0] > 80))
    print('  >80 tasks (max, runs at max):', sorted((x[0], x[1]) for x in rows if x[0] > 80))
