import pickle, collections, re, sys
def key(t): return ' '.join(str(t).lower().split())
for race in (49, 50, 51):
    runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
    tasks = collections.defaultdict(set); cnt = collections.Counter()
    for r in runs:
        for m, rep in r['steps']:
            tasks[key(rep)].add(r['task']); cnt[key(rep)] += 1
    gen = {k for k, v in tasks.items() if len(v) >= 3}
    print(race, 'distinct replies', len(tasks), 'generic(>=3 tasks)', len(gen), 'covering', sum(cnt[k] for k in gen), 'of', sum(cnt.values()))
