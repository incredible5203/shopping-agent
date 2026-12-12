import collections, pickle, json, sys
race, task = sys.argv[1], sys.argv[2]
groups = sys.argv[3].split(',') if len(sys.argv) > 3 else None
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
for e in eps:
    if e.get('missing') or e['race'] != race or e['task'] != task: continue
    if groups and e['group'] not in groups and e['agent'] not in groups: continue
    print('=====', e['agent'], e['group'], 'v%d' % e['vgroup'], e['passed'], e['cat'], e['term'], 'steps', e['nsteps'])
    for s in e['steps']:
        if s['role'] in ('cart', 'cartview', 'buy', 'decline'):
            print('   ', s['i'], s['tool'], json.dumps(s['args'])[:220], '->', json.dumps(s.get('obs'))[:220], s['notes'][:1])
        elif s['role'] == 'message':
            print('   ', s['i'], 'MSG', (s.get('msg') or '')[:150], '|| REPLY', (s.get('reply') or '')[:150])
