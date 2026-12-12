"""Critic check: outcomes on the 7 race-51 tasks where train v2 sent a choose-gate message (F3's list)."""
import pickle
runs = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F3/msgs51.pkl', 'rb'))
tasks = ['t-02e566fc95', 't-36bbeb0166', 't-98a06fa964', 't-bf5645d595', 't-89629fa213', 't-c04f7f9e29', 't-8bbf61b537']
tot = {}
for t in tasks:
    g = [r for r in runs if r['task'] == t]
    row = [(r['agent'], r['validator'][:5], r['passed'], r['fail']) for r in g if r['agent'] in ('train', 'sasu_v8')]
    print(t, 'field pass', sum(r['passed'] for r in g), '/', len(g), row)
    for a, v, p, f in row:
        for k in ((a, 'all'), (a, v)):
            tot.setdefault(k, [0, 0]); tot[k][0] += p; tot[k][1] += 1
print({f'{a}/{v}': f'{p}/{n}' for (a, v), (p, n) in sorted(tot.items())})
