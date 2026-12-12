"""Buy calls refused with a note (refusal shape) followed directly by another buy call: by race and group, with the
note text, the cart before/after, the outcome."""
import collections, pickle, json, re, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
c = collections.defaultdict(collections.Counter); ex = collections.defaultdict(list)
for e in eps:
    if e.get('missing'): continue
    st = e['steps']
    for k, s in enumerate(st[:-1]):
        if s['role'] == 'buy' and s['notes']:
            n = st[k + 1]
            key = (e['race'], e['group'])
            c[key]['buy_with_note'] += 1
            c[key]['next=' + n['role']] += 1
            if n['role'] == 'buy':
                acc = not n['notes'] and n['shape'] != 'refusal'
                c[key]['immediate_rebuy_' + ('accepted' if acc else 'noted')] += 1
                if acc:
                    c[key]['immediate_rebuy_accepted_passed'] += e['passed']
                    ex[e['group']].append((e['race'], e['task'], 'v%d' % e['vgroup'], e['passed'], e['cat'], e['term'], s['notes'][:2], s['shape']))
for k in sorted(c):
    print(k, dict(sorted(c[k].items())))
for g in ['train_v2', 'sasu_v8', 'train_v1']:
    print('==', g)
    for x in ex[g]:
        print('   ', x)
