import pickle, collections, statistics
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
for race in (49, 50, 51):
    eps = pickle.load(open(f'{C}/eps{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for e in eps:
        by[e['task']].append(e)
    res = {}
    agree = collections.Counter()
    for t, g in by.items():
        placed = [e for e in g if e['term'] == 'placed_order' and e['order']]
        sizes = collections.Counter(len(e['order']) for e in placed)
        mode = sizes.most_common(1)[0][0] if sizes else 0
        passed_sizes = collections.Counter(len(e['order']) for e in g if e['passed'] and e['term'] == 'placed_order')
        pmode = passed_sizes.most_common(1)[0][0] if passed_sizes else None
        mx = max(sizes) if sizes else 0
        # distinct areas in passed orders
        res[t] = dict(mode=mode, pmode=pmode, mx=mx, n_placed=len(placed), npass=sum(e['passed'] for e in g),
                      fam=g[0]['family'], limit=max(sum(1 for m in e['msgs'] if m[2]) for e in g),
                      sizes=dict(sizes))
        if pmode is not None:
            agree[(pmode == mode)] += 1
    sev = {t: r for t, r in res.items() if r['mode'] > 1}
    print(f'== race {race}: tasks {len(res)}; several (mode>1) {len(sev)}; one {sum(1 for r in res.values() if r["mode"] == 1)}; no placed order {sum(1 for r in res.values() if r["mode"] == 0)}')
    print('   items per several task (mode):', dict(sorted(collections.Counter(r['mode'] for r in sev.values()).items())))
    print('   passing-run order size where available (several by mode):', dict(sorted(collections.Counter(r['pmode'] for r in sev.values() if r['pmode']).items())),
          ' pass-mode == placed-mode:', dict(agree))
    print('   message limit (max shopper replies) several:', dict(sorted(collections.Counter(r['limit'] for r in sev.values()).items())),
          ' one:', dict(sorted(collections.Counter(r['limit'] for r in res.values() if r['mode'] == 1).items())))
    print('   several tasks by family:', dict(collections.Counter(r['fam'] for r in sev.values())))
    print('   limit by family (all tasks):', {f: dict(collections.Counter(r['limit'] for r in res.values() if r['fam'] == f)) for f in sorted({r['fam'] for r in res.values()})})
    five = [(t, r) for t, r in sev.items() if r['mode'] >= 5 or (r['pmode'] or 0) >= 5]
    for t, r in five:
        print('   5+ item task', t, r)
