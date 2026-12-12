import collections, pickle, json, re, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
# notes by role and shape
c = collections.Counter(); ex = collections.defaultdict(list)
for e in eps:
    if e.get('missing'): continue
    for s in e['steps']:
        if s['notes']:
            c[(e['race'], s['role'], s['shape'])] += 1
            if len(ex[(s['role'], s['shape'])]) < 4:
                ex[(s['role'], s['shape'])].append((e['race'], e['task'], s['tool'], s['notes'][:2], json.dumps(s.get('obs'))[:80]))
for k, v in sorted(c.items()):
    print(k, v)
for k, v in ex.items():
    print('==', k)
    for x in v:
        print('   ', x)
