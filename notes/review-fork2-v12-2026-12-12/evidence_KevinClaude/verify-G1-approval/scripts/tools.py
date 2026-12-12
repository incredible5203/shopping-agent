import pickle, collections, json, sys
eps = pickle.load(open(sys.argv[1], 'rb'))
for r in '49 50 51'.split():
    c = collections.Counter(); m = collections.Counter(); ex = {}
    for e in eps:
        if e['race'] != r: continue
        for s in e['steps']:
            c[s['tool']] += 1
            if s['msg'] is not None or s['reply'] is not None: m[s['tool']] += 1
            if s['tool'] not in ex: ex[s['tool']] = (json.dumps(s['args'])[:150], json.dumps(s['obs'])[:200])
    print('== race', r)
    for t, n in c.most_common():
        print(f'  {t:22s} {n:7d} msg {m[t]:6d}  {ex[t][0]}  ->  {ex[t][1]}')
