"""Several-item tasks, non-pacing personas: a single item-matched point in a stacked question, answered rate by the
number of properties listed before it, and by whether it sits in the same question clause as the first property.
Also: after a confused reply to a stacked question whose point was listed later, what the next message got when it
asked that point again (first or alone) versus moved on."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import persona_mix as PM
import stacked as ST
for race in (49, 50, 51):
    runs, tasks = ST.prepare(race)
    pers = PM.persona_of(runs)
    D = collections.defaultdict(lambda: [0, 0])
    NEXT = collections.defaultdict(collections.Counter)
    for r in runs:
        task = tasks[r['task']]
        p = pers.get(r['task'], ('nopref', False))
        if task['shape'] != 'several':
            continue
        msgs = list(zip(r['asks'], r['rc']))
        for i, (asks, (kind, props)) in enumerate(msgs):
            f = ST.flat(asks)
            if len(f) < 2:
                continue
            st = [ST.status(task, q, iw) for q, iw in f]
            if st.count('point') != 1:
                continue
            j = st.index('point')
            rep, at = ST.reply_of(kind, props, f)
            ok = rep == 'answered' and at == j
            if not p[1]:
                D[(p[0], 'before: ' + (str(j) if j < 3 else '3+'))][0] += 1
                D[(p[0], 'before: ' + (str(j) if j < 3 else '3+'))][1] += ok
                if j > 0:
                    # clause of first property vs clause of the point
                    pos, first_clause, point_clause = 0, None, None
                    for ci, (props_c, iw, _) in enumerate(asks):
                        for _ in props_c:
                            if pos == 0:
                                first_clause = ci
                            if pos == j:
                                point_clause = ci
                            pos += 1
                    same = 'same clause' if first_clause == point_clause else 'later clause'
                    D[(p[0], 'later, ' + same)][0] += 1
                    D[(p[0], 'later, ' + same)][1] += ok
            # what followed a non-answer when the point was listed later
            if j > 0 and not ok and kind in ('confused', 'nopref', 'pacing') and i + 1 < len(msgs):
                nf = ST.flat(msgs[i + 1][0])
                pt = f[j][0]
                nkind, nprops = msgs[i + 1][1]
                nrep, nat = ST.reply_of(nkind, nprops, nf)
                names = [q for q, _ in nf]
                if pt in names:
                    how = 'asked the point again, ' + ('alone' if len(nf) == 1 else 'first' if names[0] == pt else 'later')
                    got = 'answered' if nrep == 'answered' and names[nat] == pt else nrep
                else:
                    how = 'did not ask it again'
                    got = 'some point answered' if nrep == 'answered' else nrep
                NEXT[(p[0], 'pacing' if p[1] else 'no pacing', kind, how)][got] += 1
    print(f'== race {race}: non-pacing several-item tasks, one point in a stacked question')
    for k in sorted(D):
        n, ok = D[k]
        print(f'   {k[0]:8s} {k[1]:24s} n={n:5d} answered {ok / max(n, 1):.0%}')
    print('   after a non-answer with the point listed later, the next message:')
    for k in sorted(NEXT):
        c = NEXT[k]; n = sum(c.values())
        print(f'   {k[0]:8s} {k[1]:9s} {k[2]:9s} {k[3]:34s} n={n:4d}  ' + ', '.join(f'{a} {b / n:.0%}' for a, b in c.most_common(4)))
