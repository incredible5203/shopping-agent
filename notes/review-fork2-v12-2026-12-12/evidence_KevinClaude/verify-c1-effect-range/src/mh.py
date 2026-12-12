"""Own MH risk difference (first stacked vs first single) within several-item tasks. Own parser, own shape, own held-back filter."""
import pickle, collections, sys, math, random, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-effect-range/src')
from width import props, width
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-effect-range/'
E = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'

def norm(t):
    return ' '.join(str(t).lower().split())

def prep(race):
    runs = pickle.load(open(f'{W}mine{race}.pkl', 'rb'))
    sh = pickle.load(open(f'{W}shape{race}.pkl', 'rb'))
    ev = pickle.load(open(f'{E}race{race}.pkl', 'rb'))['shape']
    sh = {t: (v if v else ev.get(t, 0)) for t, v in sh.items()}
    spread = collections.defaultdict(set)
    for r in runs:
        for m, rep in r['msgs']:
            spread[norm(rep)].add(r['task'])
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: {p for r in g for m, _ in r['msgs'] for p in props(m) if 2 < len(p) < 40} for t, g in by.items()}
    for r in runs:
        r['heard'] = set()
        r['fw'] = 0
        for m, rep in r['msgs']:
            w = width(m)
            if w and not r['fw']:
                r['fw'] = w
            if len(spread[norm(rep)]) < 5:
                low = norm(rep)
                r['heard'] |= {p for p in vocab[r['task']] if re.search(r'\b' + re.escape(p) + r'\b', low)}
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by.items()}
    return runs, sh, held, by

def mh_rd(tables):
    num = w = 0.0
    for a, n1, c, n0 in tables:
        N = n1 + n0
        if n1 and n0:
            num += (a * n0 - c * n1) / N; w += n1 * n0 / N
    rd = num / w
    P = Q = 0.0
    for a, n1, c, n0 in tables:
        N = n1 + n0
        if n1 and n0:
            P += (n1 * n1 * c - n0 * n0 * a + n1 * n0 * (n0 - n1) / 2) / N ** 2
            Q += (a * (n0 - c) + c * (n1 - a)) / (2 * N)
    var = (rd * P + Q) / w ** 2
    return rd, var

def boot(tables, B=4000, seed=11):
    rng = random.Random(seed); n = len(tables); vals = []
    for _ in range(B):
        s = [tables[rng.randrange(n)] for _ in range(n)]
        try:
            vals.append(mh_rd(s)[0])
        except ZeroDivisionError:
            pass
    vals.sort(); return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]

def compare(race, runs, sh, held, by, A, B, use_held=True, agents_ok=None):
    tables = []
    for t, g in by.items():
        if sh[t] <= 1 or (use_held and not held[t]):
            continue
        ga = [r for r in g if (agents_ok is None or r['agent'] in agents_ok) and A(r)]
        gb = [r for r in g if (agents_ok is None or r['agent'] in agents_ok) and B(r)]
        if ga and gb:
            tables.append((sum(r['passed'] for r in ga), len(ga), sum(r['passed'] for r in gb), len(gb)))
    rd, v = mh_rd(tables); lo, hi = boot(tables)
    nsev = sum(1 for t in sh if sh[t] > 1)
    return rd, rd - 1.96 * math.sqrt(v), rd + 1.96 * math.sqrt(v), lo, hi, len(tables), nsev, sum(x[1] for x in tables), sum(x[3] for x in tables)

if __name__ == '__main__':
    for race in (49, 50, 51):
        runs, sh, held, by = prep(race)
        fs = collections.defaultdict(lambda: [0, 0])
        for r in runs:
            if sh[r['task']] > 1 and r['fw']:
                fs[r['agent']][0] += 1; fs[r['agent']][1] += r['fw'] == 1
        single = sorted(a for a, (n, k) in fs.items() if k / n >= 0.95); adaptive = sorted(a for a, (n, k) in fs.items() if k / n <= 0.05)
        print(f'== race {race}: single-first {single}; adaptive {len(adaptive)}; mixed {sorted(set(fs)-set(single)-set(adaptive))}; '
              f'tasks with held-back (mine) {sum(1 for t in held if held[t] and sh[t]>1)} of {sum(1 for t in sh if sh[t]>1)} several-item')
        allag = set(fs)
        nsev_runs = {49: 126, 50: 98, 51: 118}[race]
        cases = [('first stacked vs first single, all agents', None, True),
                 ('same, without cruz', allag - {'cruz'}, True),
                 ('same, without cruz, NO held filter', allag - {'cruz'}, False)]
        if race == 51:
            cases += [('race 51 without Meridian', allag - {'Meridian'}, True), ('race 51 without Meridian, NO held filter', allag - {'Meridian'}, False)]
        for label, ok, uh in cases:
            rd, s_lo, s_hi, b_lo, b_hi, nt, nsev, nA, nB = compare(race, runs, sh, held, by, lambda r: r['fw'] >= 2, lambda r: r['fw'] == 1, uh, ok)
            print(f'   {label:45s}: MH RD {rd:+.4f}  Sato95 [{s_lo:+.3f},{s_hi:+.3f}]  task-boot95 [{b_lo:+.3f},{b_hi:+.3f}]  tasks {nt}/{nsev}  runs A {nA} B {nB}'
                  f'  -> x{nsev_runs} = {rd*nsev_runs:+.2f}; x{nsev_runs}*tasks/sev {rd*nsev_runs*nt/nsev:+.2f}; CI x{nsev_runs}: [{b_lo*nsev_runs:+.1f},{b_hi*nsev_runs:+.1f}]')
        rd, s_lo, s_hi, b_lo, b_hi, nt, nsev, nA, nB = compare(race, runs, sh, held, by, lambda r: r['agent'] in adaptive, lambda r: r['agent'] in set(single) - {'cruz'}, True)
        print(f'   {"policy: adaptive agents vs single-first agents":45s}: MH RD {rd:+.4f}  Sato95 [{s_lo:+.3f},{s_hi:+.3f}]  task-boot95 [{b_lo:+.3f},{b_hi:+.3f}]  tasks {nt}  runs A {nA} B {nB} -> x{nsev_runs} = {rd*nsev_runs:+.2f}')
