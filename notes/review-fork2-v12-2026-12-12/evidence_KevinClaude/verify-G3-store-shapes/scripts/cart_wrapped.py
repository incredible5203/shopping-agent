import collections, pickle, json, re, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
c = collections.Counter(); ex = collections.defaultdict(list)
for e in eps:
    if e.get('missing'): continue
    for s in e['steps']:
        if s['role'] == 'cart' and s['shape'] != 'plain':
            key = (e['race'], s['tool'])
            c[key] += 1
            if len(ex[key]) < 3:
                ex[key].append((e['group'], e['task'], json.dumps(s['args'])[:150], json.dumps(s['raw'])[:300]))
for k, v in sorted(c.items()):
    print(k, v)
    for x in ex[k]:
        print('     ', x)
