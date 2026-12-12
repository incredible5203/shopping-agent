"""Size of the agent-pair disagreements between mean-heard and all-heard (several-item tasks, >= 2 known)."""
import pickle, collections, itertools, statistics
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
def shape_of(g):
    c = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    return c.most_common(1)[0][0] if c else 0
for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/cls{race}_s5.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    for r in runs: r['heard'] = {p for p, c in r['req']}
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by.items()}
    A = collections.defaultdict(lambda: [[], [], []])
    for t, g in by.items():
        H = held[t]
        if shape_of(g) <= 1 or len(H) < 2: continue
        for r in g:
            A[r['agent']][0].append(len(r['heard'] & H) / len(H)); A[r['agent']][1].append(float(H <= r['heard'])); A[r['agent']][2].append(float(r['passed']))
    m = {n: [statistics.mean(v) for v in A[n]] for n in A}
    rows = []
    for a, b in itertools.combinations(sorted(m), 2):
        d1 = m[a][0] - m[b][0]; d2 = m[a][1] - m[b][1]; dp = m[a][2] - m[b][2]
        if d1 and d2 and (d1 > 0) != (d2 > 0):
            rows.append((abs(d1), abs(d2), (dp > 0) == (d2 > 0) if dp else None))
    rows.sort(key=lambda x: (x[0], x[1]), reverse=True)
    big = [x for x in rows if x[0] >= 0.05 and x[1] >= 0.05]
    agree = [x[2] for x in rows if x[2] is not None]
    print(f'race {race}: disagreeing pairs {len(rows)}; both |diffs| >= 5 points: {len(big)}; largest {[(round(a, 3), round(b, 3)) for a, b, _ in rows[:3]]}; '
          f'pass difference sides with all-heard in {sum(agree)}/{len(agree)}')
