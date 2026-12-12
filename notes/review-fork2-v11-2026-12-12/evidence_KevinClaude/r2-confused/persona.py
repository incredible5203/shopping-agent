"""Is 'confused' the confused persona's rendering of the no-information reply? Compare held-named / not-held-named reply mixes
in confusion-persona tasks vs other multi-item tasks; and re-asks of the same (item, property) after a confused reply."""
import pickle, collections
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
IC = pickle.load(open(HERE + 'itemcount.pkl', 'rb'))
for race in (50, 49):
    rows, hs = pickle.load(open(HERE + f'rows{race}.pkl', 'rb'))
    CT = {r['task'] for r in rows if r['kind'] == 'confused'}
    multi = {t for t, v in IC[race].items() if (v or 3) >= 2}
    print(f'=== race {race}')
    for grp, sel in (('confusion tasks', lambda r: r['task'] in CT), ('other multi tasks', lambda r: r['task'] not in CT and r['task'] in multi), ('single-item tasks', lambda r: r['task'] not in multi)):
        c = collections.defaultdict(collections.Counter)
        for r in rows:
            if not sel(r) or not r['props']: continue
            c[(r['named_held'], min(r['width'], 3))][r['kind']] += 1
        for k in sorted(c):
            n = sum(c[k].values())
            print(f'   {grp:18s} held-named={k[0]!s:5s} w={k[1]} n={n:4d} ' + ' '.join(f'{x} {c[k][x]/n:.2f}' for x in ('answer', 'confused', 'nopref', 'pacing')))
    # re-asks of same item+property after a confused reply (any later message), outcome
    by = collections.defaultdict(list)
    for r in rows: by[(r['agent'], r['task'], r['run'])].append(r)
    rc = collections.Counter(); ex = []
    for k, v in by.items():
        v.sort(key=lambda r: r['idx'])
        for i, r in enumerate(v):
            if r['kind'] != 'confused' or not r['props']: continue
            for r2 in v[i + 1:]:
                if r2['props'] and r2['item'] == r['item'] and set(r2['props']) & set(r['props']):
                    rc[('reask', r2['kind'])] += 1
                    if len(ex) < 6: ex.append((k, r['q'], r2['q'], r2['kind']))
                    break
    print('   re-ask same item+property after confused:', dict(rc))
    for x in ex: print('     ', x)
