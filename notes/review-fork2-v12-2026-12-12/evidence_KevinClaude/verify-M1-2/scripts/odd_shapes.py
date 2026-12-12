import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/scripts')
import lib
for race in (49, 50, 51):
    runs = lib.load(race)
    gen, fam, cnt, tasks = lib.pools(runs)
    shape, nitems, by = lib.shapes(runs)
    per = collections.defaultdict(collections.Counter)
    for r in runs:
        for _, m, rep in r['pairs']:
            per[r['task']][lib.rclass(rep, gen)] += 1
    for t, g in by.items():
        c = collections.Counter(r['ncart'] for r in g if r['term'] == 'placed_order')
        top = c.most_common(2)
        ambiguous = len(top) > 1 and top[1][1] >= 0.6 * top[0][1]
        odd = (shape[t] == 'one' and per[t]['confused'] >= 3) or ambiguous
        if odd:
            print(race, t, shape[t], 'cart sizes', dict(c), 'replies', dict(per[t]), 'passed', sum(r['passed'] for r in g), '/', len(g))
