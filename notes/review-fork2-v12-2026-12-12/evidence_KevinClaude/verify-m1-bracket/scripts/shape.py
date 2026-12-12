import pickle, collections, sys
for race in (49, 50, 51):
    runs = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/data/race{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    shape = {}; src = collections.Counter(); incons = 0
    for t, g in by.items():
        p = collections.Counter(r['basket_n'] for r in g if r['passed'] and r['basket_n'])
        o = collections.Counter(r['basket_n'] for r in g if r['basket_n'])
        if p:
            shape[t] = p.most_common(1)[0][0]; src['passing'] += 1
            if len(p) > 1: incons += 1
        elif o:
            shape[t] = o.most_common(1)[0][0]; src['placed'] += 1
        else:
            shape[t] = 0; src['none'] += 1
    dist = collections.Counter(shape.values())
    print('race', race, 'shape source', dict(src), 'tasks with >1 passing basket size', incons, 'shape dist', sorted(dist.items()))
    pickle.dump(shape, open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/data/shape{race}.pkl', 'wb'))
    # compare with c1-evidence pickles' shape (cross-check only)
    try:
        d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
        agree = sum(1 for t in shape if (shape[t] > 1) == (d['shape'].get(t, 0) > 1))
        print('   agreement with c1 pickles on several/one:', agree, 'of', len(shape))
    except Exception as ex:
        print('   c1 compare failed', ex)
