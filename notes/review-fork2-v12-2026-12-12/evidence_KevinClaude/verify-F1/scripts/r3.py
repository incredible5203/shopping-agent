import collections, os, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1/scripts')
import prep as PR, moves as M  # noqa

def fmt(t):
    b, se, k = t
    return f'{b:+.1%} (SE {se:.1%}, {k} tasks)'

def rate(rs):
    return (sum(x['y'] for x in rs) / len(rs), len(rs)) if rs else (float('nan'), 0)

SHOW = os.environ.get('SHOW')
for race in (49, 50, 51):
    runs, by, vocab, shape, held, spread = PR.prep(race)
    rows = []
    for r in runs:
        if shape[r['task']] != 'several':
            continue
        pairs = r['pairs']
        for i in range(len(pairs) - 1):
            m = pairs[i][0]
            props = PR.props_ordered(m)
            if not props or r['cls'][i][0] != 'confused':
                continue
            nxt = PR.props_ordered(pairs[i + 1][0])
            if not nxt:
                continue
            shared = set(nxt) & set(props)
            si = M.same_item(M.item_of(m), M.item_of(pairs[i + 1][0]))
            if shared:
                mv = 'same prop, same item' if si in (True, None) else 'same prop, other item'
            else:
                mv = 'new props, same item' if si in (True, None) else 'new props, other item'
            y = 1 if r['cls'][i + 1][0] == 'requirement' else 0
            rows.append({'agent': r['agent'], 'task': r['task'], 'mv': mv, 'y': y,
                         'any': 1 if shared else 0, 'faith': 1 if mv == 'same prop, same item' else 0,
                         'named_held': bool(set(props) & held[r['task']]), 'm': m, 'n': pairs[i + 1][0],
                         'rep': pairs[i][1], 'nrep': pairs[i + 1][1]})
    print(f'== race {race}: confused replies to property questions in several-item tasks, followed by a property question: {len(rows)}')
    for mv in ('same prop, same item', 'same prop, other item', 'new props, same item', 'new props, other item'):
        p, n = rate([x for x in rows if x['mv'] == mv])
        print(f'   {mv:24s} n={n:5d} next reply requirement {p:.1%}')
    for key, label in (('any', "reviewer's re-ask (any shared property) vs only new"), ('faith', 'R3-faithful: same property of the same item vs everything else')):
        a, na = rate([x for x in rows if x[key]]); b, nb = rate([x for x in rows if not x[key]])
        print(f'   {label}: pooled {a:.1%} (n={na}) vs {b:.1%} (n={nb}) diff {a - b:+.1%}; agent+task FE {fmt(M.twoway_fe(rows, key, "y"))}')
        wt = M.within_task(rows, key, 'y')
        print(f'      within-task (MH weights) {wt[0]:+.1%} over {wt[1]} tasks (re-ask better {wt[2]}, worse {wt[3]})')
        for nh in (True, False):
            sub = [x for x in rows if x['named_held'] == nh]
            a, na = rate([x for x in sub if x[key]]); b, nb = rate([x for x in sub if not x[key]])
            print(f'      confused question {"named" if nh else "named no"} held-back property: {a:.1%} (n={na}) vs {b:.1%} (n={nb}); FE {fmt(M.twoway_fe(sub, key, "y"))}')
    agents = collections.defaultdict(collections.Counter)
    for x in rows:
        agents[x['agent']][x['mv']] += 1
    for a in ('sasu_v8', 'train', 'Star'):
        if a in agents:
            print(f'   {a}: {dict(agents[a])}')
    if SHOW and int(SHOW) == race:
        import random
        random.seed(5)
        ss = [x for x in rows if x['mv'] == 'same prop, same item']
        for x in random.sample(ss, min(12, len(ss))):
            print('   --', x['agent'], x['task'], 'y=', x['y'])
            print('      Q1:', x['m'][:140]); print('      A1:', x['rep'][:140])
            print('      Q2:', x['n'][:140]); print('      A2:', x['nrep'][:140])
