import sys, collections, statistics, pickle
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/scripts')
import lib
for race in (49, 50, 51):
    runs = lib.load(race)
    gen, fam, cnt, tasks = lib.pools(runs)
    shape, nitems, by = lib.shapes(runs)
    famof = {t: g[0]['family'] for t, g in by.items()}
    pacing_fams = {fam[k] for k, v in gen.items() if v == 'pacing'}
    nag = len({r['agent'] for r in runs})
    drew, asked_st, drew_given_st = [], [], []
    per_task_rate = []
    for t, g in by.items():
        if famof[t] not in pacing_fams:
            continue
        ag_drew = {r['agent'] for r in g for _, m, rep in r['pairs'] if lib.rclass(rep, gen) == 'pacing'}
        ag_st = {r['agent'] for r in g for _, m, rep in r['pairs'] if m and lib.width(m) >= 2}
        drew.append(len(ag_drew)); asked_st.append(len(ag_st))
        if ag_st:
            drew_given_st.append(len(ag_drew & ag_st) / len(ag_st))
        st = [(lib.rclass(rep, gen) == 'pacing') for r in g for _, m, rep in r['pairs'] if m and lib.width(m) >= 2]
        if st:
            per_task_rate.append((sum(st) / len(st), len(st), shape[t], t))
    print(f'race {race}: pacing-world tasks {len(drew)}; agents {nag}; agents drawing pacing per task: median {statistics.median(drew)}, min {min(drew)}, max {max(drew)}; '
          f'agents asking a stacked question per task: median {statistics.median(asked_st)}; among those, share that drew pacing: median {statistics.median(drew_given_st):.0%}')
    rates = sorted(per_task_rate)
    print('   per-task pacing share of stacked questions (pacing worlds): min/p10/median/p90/max',
          [f'{x:.0%}' for x in (rates[0][0], rates[len(rates)//10][0], statistics.median([r[0] for r in rates]), rates[9*len(rates)//10][0], rates[-1][0])])
    print('   lowest:', [(f'{r[0]:.0%}', r[1], r[2], r[3]) for r in rates[:4]])
    # same for non-pacing worlds: number of stacked questions per task
    ns = []
    for t, g in by.items():
        if famof[t] in pacing_fams: continue
        ns.append(sum(1 for r in g for _, m, rep in r['pairs'] if m and lib.width(m) >= 2))
    print(f'   non-pacing-world tasks {len(ns)}: stacked questions per task median {statistics.median(ns)}, min {min(ns)}; total {sum(ns)}; pacing replies 0')
