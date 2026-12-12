import pickle, collections, re
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
TOT = re.compile(r'\b(total|comes to|grand total|altogether|in all)\b', re.I)
for race in (49, 50, 51):
    eps = pickle.load(open(f'{C}/eps{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for e in eps:
        by[e['task']].append(e)
    # shape by mode of placed order size
    shape = {}
    for t, g in by.items():
        s = collections.Counter(len(e['order']) for e in g if e['term'] == 'placed_order' and e['order'])
        shape[t] = s.most_common(1)[0][0] if s else 0
    fams = sorted({e['family'] for e in eps})
    print(f'== race {race}')
    for f in fams:
        fe = [e for e in eps if e['family'] == f]
        said = [e for e in fe if any(m[1] and '?' not in m[1] and TOT.search(m[1]) for m in e['msgs'])]
        agents = collections.Counter(e['agent'] for e in said)
        print(f'  world {f}: runs {len(fe)}; runs stating a total (non-question msg) {len(said)}; agents {len(agents)} of {len({e["agent"] for e in fe})}')
        # outcomes for placed runs by whether a total statement was made
        for lab, grp in (('stated', said), ('not stated', [e for e in fe if e not in said])):
            pl = [e for e in grp if e['term'] == 'placed_order']
            c = collections.Counter(e['cat'] or 'correct' for e in pl)
            n = len(pl)
            if n:
                print(f'      {lab:10s} placed {n:4d}: ' + ', '.join(f'{k} {v / n:.0%}' for k, v in c.most_common(4)))
