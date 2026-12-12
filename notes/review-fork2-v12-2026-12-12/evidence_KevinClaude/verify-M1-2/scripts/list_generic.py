import pickle, collections, re, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/cache'
def norm(t):
    return ' '.join(str(t or '').strip().split())
race = int(sys.argv[1])
runs = pickle.load(open(f'{C}/runs{race}.pkl', 'rb'))
tasks = collections.defaultdict(set); fam = {}; cnt = collections.Counter()
for r in runs:
    for _, m, rep in r['pairs']:
        if rep:
            k = norm(rep); tasks[k].add(r['task']); fam[k] = r['family']; cnt[k] += 1
gen = [k for k in cnt if len(tasks[k]) >= 5]
for f in sorted({fam[k] for k in gen}):
    print('#### family', f)
    for k in sorted([k for k in gen if fam[k] == f], key=lambda k: -cnt[k]):
        print(f'  n={cnt[k]:4d} t={len(tasks[k]):2d} | {k}')
