"""Does the unit matter? Per agent on several-item tasks with >= 2 known properties (my reader): mean share of known
properties heard vs share of runs hearing every one; pairwise sign disagreements between agents, and rank correlation
of each with the agents' pass rate on the same runs."""
import pickle, collections, itertools, statistics, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
MINK = int(sys.argv[1]) if len(sys.argv) > 1 else 2

def shape_of(g):
    c = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    return c.most_common(1)[0][0] if c else 0

def ranks(x):
    order = sorted(range(len(x)), key=lambda i: x[i])
    r = [0.0] * len(x)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and x[order[j + 1]] == x[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2
        i = j + 1
    return r

def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    return statistics.correlation(ra, rb)

for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/cls{race}_s5.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    for r in runs: r['heard'] = {p for p, c in r['req']}
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by.items()}
    A = collections.defaultdict(lambda: [[], [], []])
    for t, g in by.items():
        H = held[t]
        if shape_of(g) <= 1 or len(H) < MINK: continue
        for r in g:
            A[r['agent']][0].append(len(r['heard'] & H) / len(H))
            A[r['agent']][1].append(float(H <= r['heard']))
            A[r['agent']][2].append(float(r['passed']))
    names = sorted(A)
    m = {n: [statistics.mean(v) for v in A[n]] for n in names}
    dis = tot = 0
    for a, b in itertools.combinations(names, 2):
        d1 = m[a][0] - m[b][0]; d2 = m[a][1] - m[b][1]
        if d1 and d2:
            tot += 1
            dis += (d1 > 0) != (d2 > 0)
    x0 = [m[n][0] for n in names]; x1 = [m[n][1] for n in names]; y = [m[n][2] for n in names]
    print(f'race {race}: tasks with >= {MINK} known, agents {len(names)}, runs/agent ~{len(A[names[0]][0])}; '
          f'pairs where mean-heard and all-heard disagree in sign: {dis}/{tot}; '
          f'Spearman with pass rate: mean-heard {spearman(x0, y):.2f}, all-heard {spearman(x1, y):.2f}')
