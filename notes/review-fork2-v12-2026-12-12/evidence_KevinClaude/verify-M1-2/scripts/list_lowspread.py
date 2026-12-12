import pickle, collections, re, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/cache'
def norm(t):
    return ' '.join(str(t or '').strip().split())
for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/runs{race}.pkl', 'rb'))
    tasks = collections.defaultdict(set); fam = {}; cnt = collections.Counter()
    for r in runs:
        for _, m, rep in r['pairs']:
            if rep:
                k = norm(rep); tasks[k].add(r['task']); fam[k] = r['family']; cnt[k] += 1
    print('=== race', race)
    for k in sorted([k for k in cnt if 2 <= len(tasks[k]) < 5], key=lambda k: -cnt[k]):
        print(f'  n={cnt[k]:4d} t={len(tasks[k]):2d} {fam[k]} | {k[:160]}')
