import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1/scripts')
import prep as PR, moves as M  # noqa

for race in (49, 50, 51):
    runs, by, vocab, shape, held, spread = PR.prep(race)
    moves = collections.Counter(); req = collections.Counter(); rows = []
    paced_runs = set(); sev_runs = 0; first_paced = 0; sev_runs_q = 0
    per_agent = collections.defaultdict(collections.Counter)
    for r in runs:
        if shape[r['task']] != 'several':
            continue
        sev_runs += 1
        pairs = r['pairs']
        qidx = [i for i, (m, _) in enumerate(pairs) if PR.props_ordered(m)]
        if qidx:
            sev_runs_q += 1
            i0 = qidx[0]
            if len(PR.props_ordered(pairs[i0][0])) >= 2 and r['cls'][i0][0] == 'pacing':
                first_paced += 1
        for i, (m, rep) in enumerate(pairs):
            order = PR.props_ordered(m)
            if len(order) < 2 or r['cls'][i][0] != 'pacing':
                continue
            paced_runs.add(id(r))
            if i + 1 >= len(pairs):
                mv = 'no next message'
            else:
                nxt = PR.props_ordered(pairs[i + 1][0])
                same = M.same_item(M.item_of(m), M.item_of(pairs[i + 1][0]))
                tag = {True: 'same item', False: 'other item', None: 'item unknown'}[same]
                if not nxt:
                    mv = 'not a property question'
                elif len(nxt) == 1:
                    mv = ('first alone' if nxt[0] == order[0] else 'other alone' if nxt[0] in order else 'new alone') + ', ' + tag
                else:
                    mv = 'stacked, ' + tag
            moves[mv] += 1
            per_agent[r['agent']][mv.split(',')[0]] += 1
            if i + 1 < len(pairs):
                y = 1 if r['cls'][i + 1][0] == 'requirement' else 0
                req[mv] += y
                if PR.props_ordered(pairs[i + 1][0]):
                    rows.append({'agent': r['agent'], 'task': r['task'], 'd': 1 if mv == 'first alone, same item' else 0, 'y': y,
                                 'd2': 1 if mv.startswith('first alone') else 0})
    tot = sum(moves.values())
    q = sum(v for k, v in moves.items() if k not in ('no next message', 'not a property question'))
    fa = sum(v for k, v in moves.items() if k.startswith('first alone'))
    print(f'== race {race}: several-item runs {sev_runs}; with a property question {sev_runs_q}; first property question stacked and paced: {first_paced} ({first_paced / sev_runs_q:.1%})')
    print(f'   pacing replies to stacked questions: {tot}; next message is a property question: {q}; first alone (any item) {fa}/{q} = {fa / q:.1%}')
    for k, v in moves.most_common():
        print(f'     {k:32s} {v:4d}  next reply requirement {req[k] / v:.1%}' if k != 'no next message' else f'     {k:32s} {v:4d}')
    b, se, k = M.twoway_fe(rows, 'd', 'y')
    b2, se2, k2 = M.twoway_fe(rows, 'd2', 'y')
    print(f'   FE first-alone-same-item vs other property questions: {b:+.1%} (SE {se:.1%}), tasks with contrast {k}; first-alone any item: {b2:+.1%} (SE {se2:.1%}), tasks {k2}')
    print('   non-first-alone by agent:', {a: sum(v for kk, v in c.items() if kk != 'first alone') for a, c in per_agent.items() if sum(v for kk, v in c.items() if kk != 'first alone')})
