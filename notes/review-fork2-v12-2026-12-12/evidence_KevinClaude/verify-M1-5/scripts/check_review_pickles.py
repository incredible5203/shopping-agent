"""Exact counts behind the review's rounded structure.out lines, from the review's own cached pickles (read-only)."""
import pickle, collections
CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/cache'
for race in (49, 50, 51):
    runs, tasks = pickle.load(open(f'{CACHE}/asks{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    W = collections.defaultdict(lambda: [0, 0]); fails_all = collections.Counter(); fails_miss = 0
    for t, task in tasks.items():
        if task['shape'] != 'several' or not task['held']: continue
        H = task['held']
        for r in by[t]:
            h = len(r['heard'] & H)
            k = 'all' if h == len(H) else ('none' if h == 0 else 'some')
            W[k][0] += 1; W[k][1] += r['passed']
            if not r['passed']:
                if k == 'all': fails_all[r['category']] += 1
                else: fails_miss += 1
    nf_all = sum(fails_all.values())
    print(race, {k: tuple(v) for k, v in W.items()}, 'failed heard-all', nf_all, dict(fails_all.most_common()),
          'failed missing', fails_miss, f'share of failures after hearing all known: {nf_all / (nf_all + fails_miss):.1%}')
