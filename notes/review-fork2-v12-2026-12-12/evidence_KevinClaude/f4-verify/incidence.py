import pickle, collections, statistics
for n in (49, 50, 51):
    runs = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f4-verify/data/r{n}o.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    sizes = {}
    rows = []
    for t, g in by.items():
        c = collections.Counter(len(r['order']) for r in g if r['order'])
        k = c.most_common(1)[0][0] if c else 0
        # passing-run size as a cross-check
        cp = collections.Counter(len(r['order']) for r in g if r['order'] and r['passed'])
        kp = cp.most_common(1)[0][0] if cp else None
        mx = max(r['step_count'] or 0 for r in g)
        p90 = sorted(r['step_count'] or 0 for r in g)[int(0.9 * (len(g) - 1))]
        rows.append((t, k, kp, mx, p90, sum(r['passed'] for r in g), len(g)))
    out = collections.Counter()
    for t, k, kp, mx, p90, ps, ng in rows:
        out[f'size {min(k, 4)}'] += 1
        if k >= 4:
            out['4+ >70 used'] += mx > 70
        if k == 3:
            out['3 >85 used'] += mx > 85
            out['3 >52 used'] += mx > 52
    print(n, dict(sorted(out.items())))
    dis = sum(1 for t, k, kp, *_ in rows if kp is not None and kp != k)
    print('   modal size vs passing-run modal size disagree on', dis, 'tasks')
    for k in (1, 2, 3, 4, 5, 6):
        m = sorted(mx for t, kk, kp, mx, *_ in rows if kk == k)
        if m:
            print(f'   size {k}: n={len(m)} max-steps-used per task: {m}')
