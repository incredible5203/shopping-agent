"""Seed vs content: what fixes the reply kind and the reply text?"""
import pickle, collections
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
for race in (50, 49):
    rows, hs = pickle.load(open(HERE + f'rows{race}.pkl', 'rb'))
    pt = collections.defaultdict(collections.Counter)
    for r in rows: pt[r['task']][r['kind']] += 1
    both = [t for t, c in pt.items() if c['confused'] and c['nopref']]
    CT = {t for t, c in pt.items() if c['confused']}
    print(f'=== race {race}: tasks with confused {len(CT)}, with nopref {sum(1 for c in pt.values() if c["nopref"])}, with both {len(both)}')
    print('   kinds in confusion tasks', dict(sum((pt[t] for t in CT), collections.Counter())), ' in other tasks', dict(sum((pt[t] for t in pt if t not in CT), collections.Counter())))
    # cross-agent groups: same task, idx, exact question text; distinct agents (run 0)
    g = collections.defaultdict(dict)
    for r in rows:
        if r['task'] in CT and r['run'] == 0: g[(r['task'], r['idx'], r['q'].strip())].setdefault(r['agent'], r)
    for cond in (True, False):
        grp = [v for v in g.values() if len(v) >= 2 and list(v.values())[0]['named_held'] == cond]
        uni = sum(1 for v in grp if len({r['kind'] for r in v.values()}) == 1)
        # expected uniform share if each agent drew confused independently with stratum rate p (p = overall rate in this held class)
        allr = [r for r in rows if r['task'] in CT and r['run'] == 0 and r['props'] and r['named_held'] == cond]
        p = sum(r['kind'] == 'confused' for r in allr) / len(allr)
        exp = sum(p ** len(v) + (1 - p) ** len(v) for v in grp)
        conf_g = sum(1 for v in grp if all(r['kind'] == 'confused' for r in v.values()))
        txt = sum(1 for v in grp if len({r['a'] for r in v.values()}) == 1)
        print(f'   cross-agent groups (same task/idx/question, >=2 agents, run 0), held-named={cond}: {len(grp)} groups, uniform kind {uni} (all-confused {conf_g}); expected uniform if independent per-agent draws at p={p:.2f}: {exp:.1f}; identical reply text in {txt}')
