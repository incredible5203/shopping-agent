import pickle, collections, re, random, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
def key(t): return re.sub(r'\s+', ' ', str(t or '').strip().lower())
for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/runs{race}.pkl', 'rb'))
    spread = collections.defaultdict(set)
    for r in runs:
        for m, rep in r['pairs']:
            spread[key(rep)].add(r['task'])
    dist = collections.Counter(min(len(v), 10) for v in spread.values())
    print('race', race, 'distinct replies', len(spread), 'spread dist (10=10+)', dict(sorted(dist.items())))
    nm = sum(len(r['pairs']) for r in runs)
    occ = collections.Counter()
    for r in runs:
        for m, rep in r['pairs']:
            occ[min(len(spread[key(rep)]), 10)] += 1
    print('   reply occurrences by spread', dict(sorted(occ.items())), 'total', nm)
    random.seed(race)
    low = [k for k, v in spread.items() if len(v) <= 2]
    of_the = sum(1 for k in low if ' of the ' in k)
    print('   low-spread (<=2) texts', len(low), 'with " of the "', of_the)
    for k in random.sample(low, 12):
        print('     ', k[:220])
