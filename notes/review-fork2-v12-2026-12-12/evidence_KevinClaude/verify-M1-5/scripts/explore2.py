import pickle, collections, re, random, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
def key(t): return re.sub(r'\s+', ' ', str(t or '').strip().lower())
for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/runs{race}.pkl', 'rb'))
    spread = collections.defaultdict(set)
    for r in runs:
        for m, rep in r['pairs']:
            spread[key(rep)].add(r['task'])
    low = [k for k, v in spread.items() if len(v) <= 2 and ' of the ' not in k]
    ref = [k for k, v in spread.items() if len(v) <= 2 and ('listing' in k)]
    random.seed(7)
    print('=== race', race, 'low-spread without of-the', len(low), 'mentioning listing', len(ref))
    for k in random.sample(low, min(10, len(low))):
        print('  -', k)
    for k in random.sample(ref, min(4, len(ref))):
        print('  REF', k)
    mid = [k for k, v in spread.items() if 3 <= len(v) <= 9]
    print('  spread 3-9 texts:', len(mid))
    for k in mid[:30]:
        print('   M', len(spread[k]), k[:160])
