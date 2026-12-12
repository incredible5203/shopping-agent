import pickle, collections, json
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
for race in (49, 50, 51):
    eps = pickle.load(open(f'{C}/eps{race}.pkl', 'rb'))
    iss = collections.Counter()
    ex = {}
    for e in eps:
        for i in e['issues'] or []:
            k = json.dumps(i, sort_keys=True)[:160]
            iss[k] += 1
    print(race, 'episodes with issues', sum(1 for e in eps if e['issues']), 'distinct', len(iss))
    for k, n in iss.most_common(10):
        print('   ', n, k)
    print('   end reasons', collections.Counter(e['end_reason'] for e in eps).most_common(5))
    print('   categories', collections.Counter(e['cat'] for e in eps).most_common(8))
