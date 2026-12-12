"""Seed structure: same agent, same task, same message index, two runs (two validators)."""
import pickle, collections
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
for race in (50, 49):
    rows, hs = pickle.load(open(HERE + f'rows{race}.pkl', 'rb'))
    CT = {r['task'] for r in rows if r['kind'] == 'confused'}
    by = {(r['agent'], r['task'], r['run'], r['idx']): r for r in rows}
    c = collections.Counter()
    ex = []
    for (ag, t, run, i), r0 in by.items():
        if run != 0 or t not in CT: continue
        r1 = by.get((ag, t, 1, i))
        if not r1: continue
        sameq = r0['q'].strip() == r1['q'].strip()
        key = 'sameQ' if sameq else 'diffQ'
        c[(key, 'pairs')] += 1
        c[(key, 'same_text')] += r0['a'] == r1['a']
        c[(key, 'same_kind')] += r0['kind'] == r1['kind']
        if not sameq:
            k0, k1 = r0['kind'], r1['kind']
            c[('diffQ', 'kinds', tuple(sorted((k0, k1))))] += 1
            if k0 == k1 == 'confused': c[('diffQ', 'both_conf_same_text')] += r0['a'] == r1['a']
            # held-named status
            c[('diffQ', 'held', (r0['named_held'], r1['named_held']), 'samekind')] += k0 == k1
            c[('diffQ', 'held', (r0['named_held'], r1['named_held']), 'n')] += 1
            if r0['named_held'] == r1['named_held'] == False and k0 != k1: ex.append((ag, t, i, r0['q'], k0, r1['q'], k1))
        # cross-agent: same task, same idx, same question text, different agents
    print(f'=== race {race} (confusion tasks only)')
    for k in sorted(c, key=str): print('  ', k, c[k])
    for x in ex[:8]: print('   ex', x)
    # cross-agent same question text same idx: same reply?
    g = collections.defaultdict(list)
    for r in rows:
        if r['task'] in CT and r['run'] == 0: g[(r['task'], r['idx'], r['q'].strip())].append(r)
    cc = collections.Counter()
    for k, v in g.items():
        ags = {}
        for r in v: ags.setdefault(r['agent'], r)
        if len(ags) < 2: continue
        L = list(ags.values())
        for a in range(len(L)):
            for b in range(a + 1, len(L)):
                cc['pairs'] += 1; cc['same_kind'] += L[a]['kind'] == L[b]['kind']; cc['same_text'] += L[a]['a'] == L[b]['a']
    print('  cross-agent, same task/idx/question text (run 0):', dict(cc))
