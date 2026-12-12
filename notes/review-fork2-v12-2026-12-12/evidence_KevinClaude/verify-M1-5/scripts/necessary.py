"""Claims (i)-(iii) recomputed with the independent reader: several-item tasks (most common placed-order size > 1),
known held-back property = property stated in a requirement reply in >= 2 runs of the task."""
import pickle, collections, re, sys, statistics
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
SPREAD = int(sys.argv[1]) if len(sys.argv) > 1 else 5
MINRUNS = int(sys.argv[2]) if len(sys.argv) > 2 else 2
LEVEL = sys.argv[3] if len(sys.argv) > 3 else 'prop'

def shape_of(g):
    c = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    return c.most_common(1)[0][0] if c else 0

for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/cls{race}_s{SPREAD}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    for r in runs:
        if LEVEL == 'prop':
            r['heard'] = {p for p, c in r['req']}
        else:
            r['heard'] = {(p, c) for p, c in r['req']}
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= MINRUNS} for t, g in by.items()}
    size = {t: shape_of(g) for t, g in by.items()}
    sev = [t for t in by if size[t] > 1]
    one = [t for t in by if size[t] == 1]
    W = collections.defaultdict(lambda: [0, 0])
    passes_missing = []
    tasks_with_all = 0; tasks_all_none_passed = 0; cats_none = collections.Counter()
    for t in sev:
        H = held[t]
        if not H: continue
        allruns = []
        for r in by[t]:
            h = len(r['heard'] & H)
            k = 'all' if h == len(H) else ('none' if h == 0 else 'some')
            W[k][0] += 1; W[k][1] += r['passed']
            if k != 'all' and r['passed']:
                passes_missing.append((t, r['agent'], sorted(H - r['heard'])))
            if k == 'all': allruns.append(r)
        if allruns:
            tasks_with_all += 1
            if not any(r['passed'] for r in allruns):
                tasks_all_none_passed += 1
                cats_none.update(r['category'] for r in allruns)
    nk = [t for t in sev if held[t]]
    miss_n = W['none'][0] + W['some'][0]; miss_p = W['none'][1] + W['some'][1]
    print(f'== race {race} (spread {SPREAD}, known = heard in >= {MINRUNS} runs, level {LEVEL})')
    print(f'   tasks: several {len(sev)}, one {len(one)}, other {len(by) - len(sev) - len(one)}; several with a known point {len(nk)}')
    print(f'   several-item runs on tasks with a known point: none {W["none"][1]}/{W["none"][0]}, some {W["some"][1]}/{W["some"][0]}, '
          f'all {W["all"][1]}/{W["all"][0]} = {W["all"][1] / max(W["all"][0], 1):.1%}')
    print(f'   missed any known point: {miss_p} passes of {miss_n}')
    for x in passes_missing[:8]:
        print('      PASS WHILE MISSING', x)
    print(f'   tasks with a heard-all run {tasks_with_all}; none of those runs passed in {tasks_all_none_passed}; their outcomes {dict(cats_none.most_common())}')
    # one-item tasks for contrast
    W1 = collections.defaultdict(lambda: [0, 0])
    for t in one:
        H = held[t]
        if not H: continue
        for r in by[t]:
            h = len(r['heard'] & H)
            k = 'all' if h == len(H) else ('none' if h == 0 else 'some')
            W1[k][0] += 1; W1[k][1] += r['passed']
    print(f'   (contrast) one-item runs on tasks with a known point: ' + ', '.join(f'{k} {W1[k][1]}/{W1[k][0]}' for k in ('none', 'some', 'all')))
