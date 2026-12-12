"""(2) Within task and message index: does a one-property question change P(confused) vs a stacked question?
Strata = (task, idx) in confusion-persona tasks. Exposure single (width 1) vs stacked (width >= 2). Parsed questions only.
Unit: one message per agent per stratum (run 0); sensitivity: run 1, and agent-level average of both runs.
MH risk difference and MH odds ratio; decomposition by whether the question names a held property; within-agent natural experiment."""
import pickle, collections, math, random
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
def mh(strata):
    # strata: list of (a=exp&out, b=exp&~out, c=unexp&out, d=unexp&~out)
    num_rd = den_rd = 0.0; num_or = den_or = 0.0
    for a, b, c, d in strata:
        n1, n0 = a + b, c + d; n = n1 + n0
        if n1 == 0 or n0 == 0: continue
        num_rd += (a * n0 - c * n1) / n; den_rd += n1 * n0 / n
        num_or += a * d / n; den_or += b * c / n
    return (num_rd / den_rd if den_rd else float('nan')), (num_or / den_or if den_or else float('inf')), den_rd
def boot_rd(groups, B=2000, seed=7):
    # cluster bootstrap over tasks
    rnd = random.Random(seed); tasks = list(groups)
    vals = []
    for _ in range(B):
        s = [st for t in (rnd.choice(tasks) for _ in tasks) for st in groups[t]]
        vals.append(mh(s)[0])
    vals = sorted(v for v in vals if v == v)
    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals))]
for race in (50, 49):
    rows, hs = pickle.load(open(HERE + f'rows{race}.pkl', 'rb'))
    CT = {r['task'] for r in rows if r['kind'] == 'confused'}
    R = [r for r in rows if r['task'] in CT and r['props']]
    print(f'=== race {race}: {len(CT)} confusion tasks')
    for label, sel in (('run0', lambda r: r['run'] == 0), ('run1', lambda r: r['run'] == 1)):
        for outcome in ('confused', 'answer', 'pacing'):
            for cond in ('all', 'held-named', 'not-held-named'):
                S = collections.defaultdict(lambda: [0, 0, 0, 0])
                for r in R:
                    if not sel(r): continue
                    if cond == 'held-named' and not r['named_held']: continue
                    if cond == 'not-held-named' and r['named_held']: continue
                    y = r['kind'] == outcome; x = r['width'] == 1
                    S[(r['task'], r['idx'])][(0 if x else 2) + (0 if y else 1)] += 1
                strata = [tuple(v) for v in S.values()]
                rd, orr, w = mh(strata)
                inf = sum(1 for a, b, c, d in strata if a + b and c + d)
                ex = sum(a + b for a, b, c, d in strata if a + b and c + d); un = sum(c + d for a, b, c, d in strata if a + b and c + d)
                pe = sum(a for a, b, c, d in strata if a + b and c + d) / max(1, ex); pu = sum(c for a, b, c, d in strata if a + b and c + d) / max(1, un)
                groups = collections.defaultdict(list)
                for (t, i), v in S.items(): groups[t].append(tuple(v))
                lo, hi = boot_rd(groups, B=1000) if cond == 'all' else (float('nan'), float('nan'))
                print(f'  {label} outcome={outcome:8s} {cond:15s} informative strata {inf:3d}  single n={ex:4d} p={pe:.3f}  stacked n={un:4d} p={pu:.3f}  MH RD(single-stacked)={rd:+.3f} [task-boot 95% {lo:+.3f},{hi:+.3f}]  MH OR={orr:.2f}')
    # P(named held | width) within strata
    S = collections.defaultdict(lambda: [0, 0, 0, 0])
    for r in R:
        if r['run'] != 0: continue
        x = r['width'] == 1; y = r['named_held']
        S[(r['task'], r['idx'])][(0 if x else 2) + (0 if y else 1)] += 1
    rd, orr, w = mh([tuple(v) for v in S.values()])
    print(f'  run0 P(names a held property): MH RD(single-stacked)={rd:+.3f} OR={orr:.2f}')
    # agent-level: average over the two runs per (agent, task, idx) when both runs have same width class
    # within-agent natural experiment: same agent/task/idx, run0 vs run1 differ in width class
    by = {(r['agent'], r['task'], r['run'], r['idx']): r for r in R}
    c = collections.Counter()
    for (ag, t, run, i), r0 in by.items():
        if run != 0: continue
        r1 = by.get((ag, t, 1, i))
        if not r1: continue
        s0, s1 = r0['width'] == 1, r1['width'] == 1
        if s0 == s1: continue
        single, stacked = (r0, r1) if s0 else (r1, r0)
        c['pairs'] += 1
        c[('single_conf', single['kind'] == 'confused', 'stacked_conf', stacked['kind'] == 'confused')] += 1
    print('  within-agent (same seed) run pairs with different width class:', sorted(c.items(), key=str))
