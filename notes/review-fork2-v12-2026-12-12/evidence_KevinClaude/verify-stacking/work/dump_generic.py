import pickle, collections, re, sys
def key(t): return ' '.join(str(t).lower().split())
race = int(sys.argv[1])
runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
tasks = collections.defaultdict(set); cnt = collections.Counter()
for r in runs:
    for m, rep in r['steps']:
        tasks[key(rep)].add(r['task']); cnt[key(rep)] += 1
gen = sorted((k for k, v in tasks.items() if len(v) >= 3), key=lambda k: -cnt[k])
for i, k in enumerate(gen):
    print(f'{i:3d} n={cnt[k]:4d} t={len(tasks[k]):3d} | {k}')
