import pickle, collections, re, random, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
def key(t): return re.sub(r'\s+', ' ', str(t or '').strip().lower())
random.seed(11)
for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/cls{race}_s5.pkl', 'rb'))
    seen = {}
    for r in runs:
        for (m, rep), rc in zip(r['pairs'], r['rc']):
            if rc[0] != 'generic':
                seen[key(rep)] = rc
    items = list(seen.items())
    print('=== race', race, 'distinct non-generic', len(items))
    noof = [x for x in items if ' of the ' not in x[0]]
    withof_nocat = [x for x in items if ' of the ' in x[0] and x[1][2] is None]
    print('  without of-the:', len(noof), ' with of-the but no category found:', len(withof_nocat))
    for k, rc in random.sample(noof, 14):
        print('   NOOF', rc[1], '|', k[:200])
    for k, rc in random.sample(withof_nocat, min(10, len(withof_nocat))):
        print('   OFNOCAT', rc[1], '|', k[:200])
    unc = [x for x in items if x[1][0] == 'unclassed']
    for k, rc in unc[:6]:
        print('   UNC', k[:200])
