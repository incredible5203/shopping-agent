import pickle, collections, sys, math
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-effect-range/src')
from mh import prep, mh_rd, boot
def run_cmp(race, runs, sh, held, by, A, B, use_held=True):
    tables = []
    for t, g in by.items():
        if sh[t] <= 1 or (use_held and not held[t]): continue
        ga = [r for r in g if A(r)]; gb = [r for r in g if B(r)]
        if ga and gb:
            tables.append((sum(r['passed'] for r in ga), len(ga), sum(r['passed'] for r in gb), len(gb)))
    rd, v = mh_rd(tables); lo, hi = boot(tables)
    return rd, lo, hi, len(tables), sum(x[1] for x in tables), sum(x[3] for x in tables)
for race in (49, 50, 51):
    runs, sh, held, by = prep(race)
    fs = collections.defaultdict(lambda: [0, 0])
    for r in runs:
        if sh[r['task']] > 1 and r['fw']:
            fs[r['agent']][0] += 1; fs[r['agent']][1] += r['fw'] == 1
    adaptive = {a for a, (n, k) in fs.items() if k / n <= 0.05}
    print(f'== race {race}: per-agent pass rates (one-item | several-item), single-first share in several-item')
    rows = []
    for a in sorted(fs):
        rs = [r for r in runs if r['agent'] == a]
        one = [r for r in rs if sh[r['task']] <= 1]; sev = [r for r in rs if sh[r['task']] > 1]
        rows.append((sum(r['passed'] for r in sev) / len(sev), a, sum(r['passed'] for r in one), len(one), sum(r['passed'] for r in sev), len(sev), fs[a][1] / fs[a][0]))
    for x in sorted(rows, reverse=True):
        print(f'   {x[1]:20s} one {x[2]:3d}/{x[3]}  several {x[4]:3d}/{x[5]} ({x[0]:.1%})  single-first {x[6]:.0%}')
    nsev = {49: 126, 50: 98, 51: 118}[race]
    variants = []
    if race == 51:
        variants = [
            ('first stacked vs first single, w/o Meridian, w/o train 5E2L', lambda r: r['fw'] >= 2 and r['agent'] != 'Meridian', lambda r: r['fw'] == 1 and r['agent'] != 'Meridian' and not (r['agent'] == 'train' and r['validator'].startswith('5E2L'))),
            ('policy: adaptive vs {Star, train}', lambda r: r['agent'] in adaptive, lambda r: r['agent'] in ('Star', 'train')),
            ('policy: adaptive vs {Star, train@Crucible}', lambda r: r['agent'] in adaptive, lambda r: r['agent'] == 'Star' or (r['agent'] == 'train' and r['validator'].startswith('5CAQ'))),
            ('policy: adaptive vs {Meridian}', lambda r: r['agent'] in adaptive, lambda r: r['agent'] == 'Meridian'),
            ('policy: adaptive vs {Star}', lambda r: r['agent'] in adaptive, lambda r: r['agent'] == 'Star'),
            ('policy: adaptive vs {train}', lambda r: r['agent'] in adaptive, lambda r: r['agent'] == 'train'),
            ('sasu_v8 vs train (both validators)', lambda r: r['agent'] == 'sasu_v8', lambda r: r['agent'] == 'train'),
            ('sasu_v8@Crucible vs train@Crucible', lambda r: r['agent'] == 'sasu_v8' and r['validator'].startswith('5CAQ'), lambda r: r['agent'] == 'train' and r['validator'].startswith('5CAQ')),
        ]
    elif race == 50:
        variants = [
            ('policy: adaptive vs {Star}', lambda r: r['agent'] in adaptive, lambda r: r['agent'] == 'Star'),
            ('policy: adaptive vs {train}', lambda r: r['agent'] in adaptive, lambda r: r['agent'] == 'train'),
            ('sasu_v8 vs train', lambda r: r['agent'] == 'sasu_v8', lambda r: r['agent'] == 'train'),
        ]
    else:
        variants = [
            ('policy: adaptive vs {GLORY}', lambda r: r['agent'] in adaptive, lambda r: r['agent'] == 'GLORY'),
            ('first stacked vs first single, w/o cruz, w/o GLORY', lambda r: r['fw'] >= 2 and r['agent'] not in ('cruz', 'GLORY'), lambda r: r['fw'] == 1 and r['agent'] not in ('cruz', 'GLORY')),
            ('first stacked vs first single, w/o cruz, w/o MAGIC', lambda r: r['fw'] >= 2 and r['agent'] not in ('cruz', 'MAGIC'), lambda r: r['fw'] == 1 and r['agent'] not in ('cruz', 'MAGIC')),
        ]
    for label, A, B in variants:
        for uh in (True, False):
            try:
                rd, lo, hi, nt, nA, nB = run_cmp(race, runs, sh, held, by, A, B, uh)
                print(f'   {label:60s} held={"Y" if uh else "N"}: RD {rd*100:+.1f} pts  boot95 [{lo*100:+.1f},{hi*100:+.1f}]  tasks {nt} runs {nA}/{nB}  x{nsev} = {rd*nsev:+.1f} [{lo*nsev:+.1f},{hi*nsev:+.1f}]')
            except ZeroDivisionError:
                print('   ', label, 'n/a')
