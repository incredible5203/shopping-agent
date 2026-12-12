import sys; sys.dont_write_bytecode=True
import pickle, collections
rows = pickle.load(open(sys.argv[1], 'rb'))
def grp(r): return f"r{r['race']} {r['agent']}"
G = collections.defaultdict(list)
for r in rows: G[grp(r)].append(r)
for g, rs in sorted(G.items()):
    print(f'=== {g}: {len(rs)} replies; classes', dict(collections.Counter(r['klass'] for r in rs)))
    pq = [r for r in rs if r['propq']]
    print(f'  property questions {len(pq)}; size<=1: {sum(r["size"]<=1 for r in pq)}')
    # quiet gate
    qs = collections.Counter((r['klass'], r['quiet_sasu'], r['quiet_v11']) for r in pq)
    print('  quiet gate (class, sasu/v8 quiet, v11 quiet): count')
    for k, v in sorted(qs.items()): 
        if k[1] or k[2]: print('    ', k, v)
    d = [r for r in pq if r['quiet_sasu'] and not r['quiet_v11']]
    print('  sasu/v8 skip read but v11 reads:', len(d), dict(collections.Counter(r['klass'] for r in d)), 'tasks', len({r['task'] for r in d}))
    # classifiers by class
    print('  classifier hits by class (HOLD, CONFUSED, DEFER, YES, NOPREF_CUE):')
    for k in ('firm', 'nopref', 'confused', 'pacing', 'ack', 'other'):
        sub = [r for r in rs if r['klass'] == k]
        if sub:
            print(f'    {k:9s} n={len(sub):4d}', {c: sum(r[c] for r in sub) for c in ('HOLD', 'CONFUSED', 'DEFER', 'YES', 'NOPREF_CUE')})
    f = [r for r in rs if r['klass'] == 'firm']
    if f:
        print(f'  firm reveals {len(f)}: kept v8 {sum(r["kept_v8"] for r in f)}, v11 hear {sum(r["kept_v11"] for r in f)}, v11 gate path {sum(r["kept_v11gate"] for r in f)}; polarity_ok {sum(bool(r["polarity_ok"]) for r in f)}')
        fm = [r for r in f if r['multi']]
        print(f'    multi-item tasks: {len(fm)}: v11 hear kept {sum(r["kept_v11"] for r in fm)}, v11 gate kept {sum(r["kept_v11gate"] for r in fm)}')
        for r in [r for r in f if not r['kept_v11']][:8]: print('     v11-hear-drop:', r['need'][:70], '|', r['a'][:120])
