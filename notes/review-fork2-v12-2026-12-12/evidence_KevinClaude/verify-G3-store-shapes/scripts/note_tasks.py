import collections, pickle, re, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
tasks = collections.defaultdict(set)
alltasks = collections.defaultdict(set)
for e in eps:
    if e.get('missing'): continue
    alltasks[e['race']].add(e['task'])
    for s in e['steps']:
        if s['notes']:
            tasks[(e['race'], 'any_call')].add(e['task'])
            if s['role'] in ('buy', 'decline'):
                tasks[(e['race'], 'buy_or_decline')].add(e['task'])
            if s['role'] == 'buy':
                tasks[(e['race'], 'buy')].add(e['task'])
            if s['role'] == 'buy' and s['shape'] == 'refusal':
                tasks[(e['race'], 'buy_refusal')].add(e['task'])
for r in ['49', '50', '51']:
    print(r, 'tasks', len(alltasks[r]), {k[1]: len(v) for k, v in tasks.items() if k[0] == r})
# per group: runs that met a note on any call vs only on checkout
for r in ['49', '50', '51']:
    c = collections.Counter()
    for e in eps:
        if e.get('missing') or e['race'] != r: continue
        any_note = any(s['notes'] for s in e['steps'])
        co = any(s['notes'] and s['role'] in ('buy', 'decline') for s in e['steps'])
        c[(e['group'], 'runs')] += 1
        c[(e['group'], 'note_any_call')] += any_note
        c[(e['group'], 'note_on_checkout_or_decline')] += co
    print(r, sorted(c.items()))
