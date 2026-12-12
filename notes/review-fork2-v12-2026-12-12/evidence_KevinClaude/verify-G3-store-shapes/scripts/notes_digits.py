import collections, pickle, re, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
c = collections.Counter(); roles = collections.defaultdict(collections.Counter)
for e in eps:
    if e.get('missing'): continue
    for s in e['steps']:
        for n in s['notes']:
            if re.search(r'\d', n):
                t = re.sub(r'\d[\d,.]*', 'N', n)
                c[(e['race'], t)] += 1
                roles[e['race']][s['role']] += 1
for r in ['49', '50', '51']:
    print('== race', r, dict(roles[r]))
    for (rr, t), n in sorted(c.items(), key=lambda x: -x[1]):
        if rr == r:
            print(f'  {n:4d} {t[:170]}')
