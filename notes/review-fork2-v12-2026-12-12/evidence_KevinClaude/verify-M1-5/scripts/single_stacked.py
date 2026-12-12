"""Claim (iv): single minus stacked within several-item tasks with known points, independent width measure:
width of a message = distinct catalogue keys of the task named in it (WMODE full) or in its first question (WMODE first).
Run groups: share of width-1 messages among messages naming >= 1 key: single >= 2/3, stacked <= 1/3."""
import pickle, collections, re, sys, statistics
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
WMODE = sys.argv[1] if len(sys.argv) > 1 else 'full'
SPREAD = 5

def shape_of(g):
    c = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    return c.most_common(1)[0][0] if c else 0

def keys_in(text, vocab):
    t = ' '.join(str(text or '').lower().split())
    if WMODE == 'first':
        t = t.split('?')[0]
    out, taken = set(), []
    for k in vocab:  # longest first
        for m in re.finditer(r'(?<![a-z0-9])' + re.escape(k) + r'(?![a-z0-9])', t):
            if not any(s <= m.start() < e for s, e in taken):
                taken.append((m.start(), m.end())); out.add(k)
    return out

res = {}
for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/cls{race}_s{SPREAD}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    for r in runs:
        r['heard'] = {p for p, c in r['req']}
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by.items()}
    vocab = {t: sorted(set().union(*[r['keys'] for r in g]), key=len, reverse=True) for t, g in by.items()}
    out = collections.defaultdict(list)
    sizes = collections.defaultdict(list)
    for t, g in by.items():
        H = held[t]
        if shape_of(g) <= 1 or not H:
            continue
        groups = {'single': [], 'stacked': []}
        for r in g:
            widths = [len(keys_in(m, vocab[t])) for m, _ in r['pairs']]
            widths = [w for w in widths if w]
            if not widths:
                continue
            share = sum(w == 1 for w in widths) / len(widths)
            if share >= 2 / 3: groups['single'].append(r)
            elif share <= 1 / 3: groups['stacked'].append(r)
        if not (groups['single'] and groups['stacked']):
            continue
        k = '1 known' if len(H) == 1 else '2+ known'
        f_mean = lambda r: len(r['heard'] & H) / len(H)
        f_all = lambda r: float(H <= r['heard'])
        f_pass = lambda r: float(r['passed'])
        d = tuple(statistics.mean(map(f, groups['single'])) - statistics.mean(map(f, groups['stacked'])) for f in (f_mean, f_all, f_pass))
        out[k].append(d)
        sizes[k].append((len(groups['single']), len(groups['stacked'])))
    print(f'== race {race} (width {WMODE})')
    for k in ('1 known', '2+ known'):
        d = out[k]
        if d:
            m = [statistics.mean(x[i] for x in d) for i in range(3)]
            ns = sum(a for a, b in sizes[k]); nk = sum(b for a, b in sizes[k])
            print(f'   {k:9s} tasks {len(d):3d} (runs single {ns}, stacked {nk}): single minus stacked: mean share heard {m[0]:+.1%}, '
                  f'runs hearing every one {m[1]:+.1%}, passed {m[2]:+.1%}'
                  + (f';  pass/heard {m[2] / m[0]:.2f}, pass/every {m[2] / m[1]:.2f}' if m[0] and m[1] else ''))
            # task-level sign agreement and spread
            sd = [statistics.pstdev(x[i] for x in d) for i in range(3)]
            print(f'             per-task sd: heard {sd[0]:.2f}, every {sd[1]:.2f}, passed {sd[2]:.2f}; se of mean passed {sd[2] / len(d) ** 0.5:.3f}, heard {sd[0] / len(d) ** 0.5:.3f}')
