"""Endings in confusion-persona multi-item tasks (race 50), train vs sasu_v8, by number of answers heard."""
import pickle, collections
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
rows, hs = pickle.load(open(HERE + 'rows50.pkl', 'rb'))
E = pickle.load(open(HERE + 'e50.pkl', 'rb'))
CT = {r['task'] for r in rows if r['kind'] == 'confused'}
ans = collections.Counter(); conf = collections.Counter(); heard = collections.defaultdict(set)
for r in rows:
    ans[(r['agent'], r['task'], r['run'])] += r['kind'] == 'answer'
    conf[(r['agent'], r['task'], r['run'])] += r['kind'] == 'confused'
    heard[(r['agent'], r['task'], r['run'])] |= r['revealed']
for ag in ('train', 'sasu_v8'):
    c = collections.Counter(); cat = collections.Counter(); st = collections.defaultdict(lambda: [0, 0])
    for e in E:
        if e['agent'] != ag or e['task'] not in CT: continue
        k = (ag, e['task'], e['run'])
        cat[(e['term'], e['cat'])] += 1
        st[ans[k]][0] += e['passed']; st[ans[k]][1] += 1
        held = hs.get(e['task'], set())
        c['held_total'] += len(held); c['held_heard'] += len(heard[k] & held)
    print(ag, 'endings', sorted(cat.items(), key=lambda x: -x[1]))
    print('   passes by answers heard:', {k: f'{v[0]}/{v[1]}' for k, v in sorted(st.items())}, ' held props heard', c['held_heard'], '/', c['held_total'])
