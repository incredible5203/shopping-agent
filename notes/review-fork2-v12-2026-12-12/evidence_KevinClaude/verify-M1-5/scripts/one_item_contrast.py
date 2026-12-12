"""One-item tasks: do runs that miss a known point pass? (review pickles and my reader)"""
import pickle, collections, re
CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/cache'
MY = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
for race in (49, 50, 51):
    runs, tasks = pickle.load(open(f'{CACHE}/asks{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    W = collections.defaultdict(lambda: [0, 0]); ex = []
    for t, task in tasks.items():
        if task['shape'] != 'one' or not task['held']: continue
        H = task['held']
        for r in by[t]:
            h = len(r['heard'] & H)
            k = 'all' if h == len(H) else ('none' if h == 0 else 'some')
            W[k][0] += 1; W[k][1] += r['passed']
            if k != 'all' and r['passed']: ex.append((t, r['agent'], sorted(H), sorted(r['heard'])))
    print('review pickles, one-item, race', race, {k: tuple(v) for k, v in W.items()})
    tc = collections.Counter(x[0] for x in ex)
    print('   tasks with passes while missing', dict(tc))
    for x in ex[:3]: print('     ', x)
