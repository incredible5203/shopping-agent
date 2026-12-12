import collections, pickle, json, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
for g in ['train_v2', 'sasu_v8']:
    c = collections.defaultdict(collections.Counter)
    for e in eps:
        if e.get('missing') or e['race'] != '51' or e['group'] != g: continue
        v = (e['vgroup'], e['validator'][:8])
        c[v]['runs'] += 1; c[v]['passed'] += e['passed']; c[v]['term=' + str(e['term'])] += 1
        c[v]['cat=' + str(e['cat'])] += 1
        nmsg = sum(1 for s in e['steps'] if s['role'] == 'message')
        c[v]['msgs'] += nmsg
        c[v]['steps'] += e['nsteps'] or 0
    for v, cc in c.items():
        print(g, v, dict(sorted(cc.items())))
