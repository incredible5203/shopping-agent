"""Confusion-task messages that name a held property: what drives confused vs answer?"""
import pickle, collections
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
for race in (50, 49):
    rows, hs = pickle.load(open(HERE + f'rows{race}.pkl', 'rb'))
    CT = {r['task'] for r in rows if r['kind'] == 'confused'}
    R = [r for r in rows if r['task'] in CT and r['named_held']]
    print(f'=== race {race}: held-named msgs in confusion tasks: {len(R)}')
    c = collections.defaultdict(collections.Counter)
    for r in R:
        pos = min(i for i, p in enumerate(r['props']) if p in r['held'])
        c[(min(r['width'], 3), pos if pos < 2 else '2+', r['idx'])][r['kind']] += 1
    for k in sorted(c, key=str):
        n = sum(c[k].values()); print('   w=%s heldpos=%s idx=%s n=%4d ' % (k[0], k[1], k[2], n) + ' '.join('%s %.2f' % (x, c[k][x] / n) for x in ('confused', 'answer', 'pacing')))
    # cross-agent same question text same task/idx, held named
    g = collections.defaultdict(dict)
    for r in rows:
        if r['task'] in CT and r['run'] == 0: g[(r['task'], r['idx'], r['q'].strip())].setdefault(r['agent'], r)
    cc = collections.Counter()
    for k, ags in g.items():
        L = list(ags.values())
        for a in range(len(L)):
            for b in range(a + 1, len(L)):
                h = L[a]['named_held']
                cc[(h, 'pairs')] += 1; cc[(h, 'same_kind')] += L[a]['kind'] == L[b]['kind']
                cc[(h, tuple(sorted((L[a]['kind'], L[b]['kind']))))] += 1
    print('  cross-agent same task/idx/question:', sorted(cc.items(), key=str))
    # does the same question text at a different index get the same kind? (same task, any agent)
    g2 = collections.defaultdict(list)
    for r in rows:
        if r['task'] in CT and r['named_held']: g2[(r['task'], r['q'].strip())].append(r)
    cc2 = collections.Counter()
    for k, v in g2.items():
        kinds = collections.Counter(r['kind'] for r in v)
        if len(v) >= 2: cc2['qs'] += 1; cc2['uniform'] += len(kinds) == 1
    print('  held-named question texts asked >=2 times in task: uniform kind', dict(cc2))
