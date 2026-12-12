"""Race tasks by modal order size and by the most steps any run used (a lower bound on the task's step limit), to bound
where fork_2's light-model plan (heavy_plan_fits) would act in races. Incidence is inferred; race model calls are not public."""
import collections, pickle
for race in (49, 50, 51):
    runs = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/data/race{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    out = collections.Counter()
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        k = sizes.most_common(1)[0][0] if sizes else 0
        mx = max(x['steps'] or 0 for x in g)
        out[f'size {min(k, 4)}'] += 1
        if k >= 4:
            out['4+ items, >70 steps used'] += mx > 70
        if k == 3:
            out['3 items, >85 steps used'] += mx > 85
        if k >= 3:
            out['3+ items, >52 steps used'] += mx > 52
    print(race, dict(sorted(out.items())))
