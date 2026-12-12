import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1/scripts')
import prep as PR, moves as M  # noqa

def fmt(b, se, k):
    return f'{b:+.1%} (SE {se:.1%}, {k} tasks)'

for race in (49, 50, 51):
    runs, by, vocab, shape, held, spread = PR.prep(race)
    nitems = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        nitems[t] = sizes.most_common(1)[0][0] if sizes else 1
    rows = []; rows_f = []
    for r in runs:
        t = r['task']
        if shape[t] != 'several' or not held[t]:
            continue
        pairs = r['pairs']
        qs = [(i, m, M.item_of(m)) for i, (m, _) in enumerate(pairs) if PR.props_ordered(m)]
        share = len(r['heard'] & held[t]) / len(held[t])
        base = {'agent': r['agent'], 'task': t, 'share': share, 'pass': 1 if r['passed'] else 0}
        if len(qs) >= 2 and qs[0][2] and qs[1][2]:
            breadth = 0 if M.same_item(qs[0][2], qs[1][2]) else 1
            c0 = r['cls'][qs[0][0]][0]
            w0 = len(PR.props_ordered(qs[0][1]))
            rows.append(dict(base, d=breadth, first=c0, w0=w0))
        # faithful R2: first k questions name k distinct items, k = min(#questions, n items)
        k = min(len(qs), nitems[t])
        if k >= 2 and all(q[2] for q in qs[:k]):
            distinct = []
            ok = True
            for q in qs[:k]:
                if any(M.same_item(q[2], d) for d in distinct):
                    ok = False
                    break
                distinct.append(q[2])
            rows_f.append(dict(base, d=1 if ok else 0, k=k))
    print(f'== race {race}')
    nb = sum(x['d'] for x in rows)
    print(f'   proxy (2nd question names another item): runs {len(rows)}, breadth {nb} ({nb / len(rows):.0%})')
    for y in ('share', 'pass'):
        print(f'     {y:5s} pooled breadth {sum(x[y] for x in rows if x["d"]) / nb:.1%} vs depth {sum(x[y] for x in rows if not x["d"]) / (len(rows) - nb):.1%}; FE ' + fmt(*M.twoway_fe(rows, 'd', y)))
    for c in ('pacing', 'confused', 'requirement', 'no preference'):
        sub = [x for x in rows if x['first'] == c]
        if not sub:
            continue
        n1 = sum(x['d'] for x in sub)
        line = f'     first reply {c:13s}: runs {len(sub):4d}, breadth {n1:4d} ({n1 / len(sub):.0%})'
        if 0 < n1 < len(sub):
            line += '; share FE ' + fmt(*M.twoway_fe(sub, 'd', 'share')) + '; pass FE ' + fmt(*M.twoway_fe(sub, 'd', 'pass'))
        print(line)
    nf = sum(x['d'] for x in rows_f)
    print(f'   faithful R2 (first min(questions, items) questions name distinct items): runs {len(rows_f)}, follow {nf} ({nf / len(rows_f):.0%})')
    for y in ('share', 'pass'):
        print(f'     {y:5s} pooled follow {sum(x[y] for x in rows_f if x["d"]) / nf:.1%} vs not {sum(x[y] for x in rows_f if not x["d"]) / (len(rows_f) - nf):.1%}; FE ' + fmt(*M.twoway_fe(rows_f, 'd', y)))
    per = collections.defaultdict(lambda: [0, 0])
    for x in rows_f:
        per[x['agent']][x['d']] += 1
    print('     follow share by agent:', '; '.join(f'{a[:10]} {v[1] / sum(v):.0%}' for a, v in sorted(per.items()) if a in ('sasu_v8', 'train', 'Star', 'ORO8', 'cruz', 'Curlew2')))
