"""Within-agent natural experiment (same agent version = same reply seed, same task, same message index, two runs):
run pairs whose question width class differs (single vs stacked). Kinds cross-tab and exact sign test on discordant confusion."""
import pickle, collections, math
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
def sign_p(w, l):
    n = w + l; k = min(w, l)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
for race in (50, 49):
    rows, hs = pickle.load(open(HERE + f'rows{race}.pkl', 'rb'))
    CT = {r['task'] for r in rows if r['kind'] == 'confused'}
    by = {(r['agent'], r['task'], r['run'], r['idx']): r for r in rows if r['props']}
    tab = collections.Counter(); tasks = collections.defaultdict(lambda: [0, 0])
    for (ag, t, run, i), r0 in by.items():
        if run != 0 or t not in CT: continue
        r1 = by.get((ag, t, 1, i))
        if not r1 or (r0['width'] == 1) == (r1['width'] == 1): continue
        s, m = (r0, r1) if r0['width'] == 1 else (r1, r0)
        tab[(s['kind'], m['kind'])] += 1
        if s['kind'] == 'confused' and m['kind'] != 'confused': tasks[t][0] += 1
        if m['kind'] == 'confused' and s['kind'] != 'confused': tasks[t][1] += 1
    w = sum(v for (a, b), v in tab.items() if a == 'confused' and b != 'confused'); l = sum(v for (a, b), v in tab.items() if b == 'confused' and a != 'confused')
    tw = sum(1 for v in tasks.values() if v[0] > v[1]); tl = sum(1 for v in tasks.values() if v[0] < v[1])
    print(f'race {race}: pairs {sum(tab.values())}; (single kind, stacked kind): {sorted(tab.items())}')
    print(f'   single-only confused {w} vs stacked-only confused {l}: sign p={sign_p(w,l):.2g}; tasks {tw} vs {tl}: p={sign_p(tw,tl):.2g}; distinct agents {len({k[0] for k in by})}')
    sa = sum(v for (a, b), v in tab.items() if a == 'answer'); ma = sum(v for (a, b), v in tab.items() if b == 'answer')
    print(f'   answers: single {sa} vs stacked {ma}; pacing: stacked {sum(v for (a,b),v in tab.items() if b=="pacing")}')
