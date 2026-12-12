"""Field table (race 50 and 49): per agent, in confusion-persona tasks: mean question width, share single-property, reply mix,
held props heard, passes; and passes in other multi-item tasks and single-item tasks."""
import pickle, collections
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
IC = pickle.load(open(HERE + 'itemcount.pkl', 'rb'))
for race in (50, 49):
    rows, hs = pickle.load(open(HERE + f'rows{race}.pkl', 'rb'))
    E = pickle.load(open(HERE + f'e{race}.pkl', 'rb'))
    CT = {r['task'] for r in rows if r['kind'] == 'confused'}
    multi = {t for t, v in IC[race].items() if (v or 3) >= 2}
    st = collections.defaultdict(collections.Counter)
    for r in rows:
        if r['task'] not in CT: continue
        c = st[r['agent']]; c['m'] += 1; c[r['kind']] += 1
        if r['props']: c['pq'] += 1; c['w'] += r['width']; c['w1'] += r['width'] == 1
    hh = collections.defaultdict(set)
    for r in rows: hh[(r['agent'], r['task'], r['run'])] |= r['revealed'] & r['held']
    ps = collections.defaultdict(collections.Counter)
    for e in E:
        g = 'P' if e['task'] in CT else ('M' if e['task'] in multi else 'S')
        ps[e['agent']][g] += e['passed']; ps[e['agent']][g + 'n'] += 1
        if g == 'P': ps[e['agent']]['heard'] += len(hh[(e['agent'], e['task'], e['run'])])
    print(f'=== race {race}: persona tasks {len(CT)}, other multi {len(multi - CT)}, single {90 - len(multi)}')
    print('%-12s %6s %6s %6s %6s %6s %6s | %8s %8s %8s %6s' % ('agent', 'meanW', 'w1', 'conf', 'answ', 'pace', 'heard', 'P pass', 'M pass', 'S pass', 'total'))
    for ag in sorted(st, key=lambda a: -ps[a]['P']):
        c = st[ag]; p = ps[ag]
        print('%-12s %6.2f %6.2f %6.2f %6.2f %6.2f %6d | %3d/%-4d %3d/%-4d %3d/%-4d %6d' % (ag, c['w'] / max(1, c['pq']), c['w1'] / max(1, c['pq']), c['confused'] / c['m'], c['answer'] / c['m'], c['pacing'] / c['m'], p['heard'],
              p['P'], p['Pn'], p['M'], p['Mn'], p['S'], p['Sn'], p['P'] + p['M'] + p['S']))
    # Spearman rank correlation across agents (excluding cruz) between persona-task conf share / mean width and persona passes
    def rank(xs):
        s = sorted(range(len(xs)), key=lambda i: xs[i]); r = [0] * len(xs); i = 0
        while i < len(s):
            j = i
            while j + 1 < len(s) and xs[s[j + 1]] == xs[s[i]]: j += 1
            for k in range(i, j + 1): r[s[k]] = (i + j) / 2
            i = j + 1
        return r
    def sp(x, y):
        rx, ry = rank(x), rank(y); n = len(x); mx = sum(rx) / n; my = sum(ry) / n
        num = sum((a - mx) * (b - my) for a, b in zip(rx, ry)); den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
        return num / den
    ags = [a for a in st if a != 'cruz' and st[a]['pq']]
    for lab, f in (('meanW', lambda a: st[a]['w'] / st[a]['pq']), ('conf share', lambda a: st[a]['confused'] / st[a]['m']), ('answer share', lambda a: st[a]['answer'] / st[a]['m']), ('held heard', lambda a: ps[a]['heard'])):
        print(f'   Spearman({lab}, persona passes) over {len(ags)} agents = {sp([f(a) for a in ags], [ps[a]["P"] for a in ags]):+.2f}')
