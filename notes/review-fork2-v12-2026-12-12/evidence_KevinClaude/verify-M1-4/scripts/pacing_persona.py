"""Is race pacing a per-task persona that hits stacked questions naming no held-back property (the kind of shopper
error M1's 'pacing only on 2+ subjects' dialect would make)? Several-item stacked questions, by task persona."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-4/scripts')
import targets as T
P = T.P
for race in (49, 50, 51):
    runs, by, held, shape, pacing = T.prep(race)
    c = collections.defaultdict(collections.Counter)
    for r in runs:
        if shape[r['task']] != 'several':
            continue
        for (m, _), k in zip(r['pairs'], r['cls']):
            a = P.asked_properties(m)
            if len(a) < 2:
                continue
            npt = len(a & held[r['task']])
            key = ('pacing task' if pacing[r['task']] else 'other task', 'names 0 held-back' if npt == 0 else 'names 1+ held-back')
            c[key][k] += 1
    print(f'== race {race}')
    for key in sorted(c):
        n = sum(c[key].values())
        print(f'   {key[0]:11s} {key[1]:19s} n={n:5d} pacing {c[key]["pacing"] / n:4.0%} confused {c[key]["confused"] / n:4.0%} requirement {c[key]["requirement"] / n:4.0%}')
