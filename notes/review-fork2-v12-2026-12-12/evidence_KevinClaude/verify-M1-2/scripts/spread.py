import pickle, collections, re, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/cache'
def norm(t):
    return ' '.join(str(t or '').strip().split())
for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/runs{race}.pkl', 'rb'))
    tasks = collections.defaultdict(set); fams = collections.defaultdict(set); cnt = collections.Counter()
    nrep = 0; nmsg = 0; empty = 0
    for r in runs:
        for _, m, rep in r['pairs']:
            if m: nmsg += 1
            if rep:
                k = norm(rep); tasks[k].add(r['task']); fams[k].add(r['family']); cnt[k] += 1; nrep += 1
            elif m:
                empty += 1
    gen = [k for k in cnt if len(tasks[k]) >= 5]
    print(race, 'messages', nmsg, 'replies', nrep, 'msg without reply', empty, 'distinct', len(cnt), 'generic(>=5 tasks)', len(gen),
          'covering', sum(cnt[k] for k in gen))
    # distribution of task spread
    sp = collections.Counter(min(len(tasks[k]), 10) for k in cnt)
    print('   spread histogram (10=10+)', sorted(sp.items()))
    # families of generic texts
    print('   generic texts by number of families', collections.Counter(len(fams[k]) for k in gen))
