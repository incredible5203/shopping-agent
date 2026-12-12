"""Pacing of stacked questions (2+ properties) in several-item tasks by message index and history (independent parse)."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-size/work')
import indep as I
for race in (49, 50, 51):
    runs, gen, held = I.build(race, None)
    ev = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    shape = ev['shape']
    tab = collections.defaultdict(lambda: [0, 0])
    tab_hist = collections.defaultdict(lambda: [0, 0])
    for r in runs:
        if shape.get(r['task'], 0) <= 1:
            continue
        prev_stack = 0; prev_paced = False
        for i, (m, rep) in enumerate(r['pairs']):
            q = I.parse_question(m)
            if not q:
                continue
            props, item = q
            if len(props) < 2:
                continue
            k = I.key(rep)
            paced = gen.get(k) == 'pacing'
            tab[min(i, 3)][0] += 1; tab[min(i, 3)][1] += paced
            h = ('first stack of run' if prev_stack == 0 else 'later stack, none paced before' if not prev_paced else 'later stack, paced before')
            tab_hist[h][0] += 1; tab_hist[h][1] += paced
            prev_stack += 1; prev_paced = prev_paced or paced
    print(f'== race {race}: stacked questions in several-item tasks, share paced')
    print('   by message index: ' + '  '.join(f'idx{k}{"+" if k == 3 else ""}: {v[1]}/{v[0]} = {v[1]/v[0]:.0%}' for k, v in sorted(tab.items())))
    print('   by history: ' + '  '.join(f'{k}: {v[1]}/{v[0]} = {v[1]/max(v[0],1):.0%}' for k, v in tab_hist.items()))
