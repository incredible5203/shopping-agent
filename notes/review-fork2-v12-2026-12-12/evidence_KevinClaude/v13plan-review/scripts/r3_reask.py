"""R3: after a confused reply in a several-item task, re-ask vs move on. Pooled (as the analysis), then within agent,
within task, within agent x task, and two-way fixed effects (agent + task) on a linear probability model.

Outcome: the next message's reply is a stated requirement (shopper_replies.reply_class). The next message is classed:
- 'same property, same item'   : shares a property with the confused message and its item words overlap (or neither names an item)
- 'same property, other item'  : shares a property, item words differ
- 'only new properties'        : no shared property
Also split by whether the confused question named a held-back property of the task (field definition).
"""
import collections, math, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/scripts')
import common as C  # noqa: E402


def rows_for(race):
    runs, by, vocab, size, held, spread = C.prepare(race)
    rows = []
    for r in runs:
        if size[r['task']] != 'several':
            continue
        pairs = r['pairs']
        for i, (message, reply) in enumerate(pairs[:-1]):
            props = C.P.asked_properties(message)
            if not props:
                continue
            kind = r['classes'][i][0]
            if kind != 'confused':
                continue
            nxt = C.P.asked_properties(pairs[i + 1][0])
            if not nxt:
                continue
            shared = set(nxt) & set(props)
            iw0, iw1 = C.item_words(message), C.item_words(pairs[i + 1][0])
            if shared:
                move = 'same prop, same item' if (iw0 == iw1 or (iw0 & iw1) or (not iw0 and not iw1)) else 'same prop, other item'
            else:
                move = 'only new properties'
            nkind, nprops = r['classes'][i + 1]
            named_held = bool(set(props) & held[r['task']])
            rows.append({'agent': r['agent'], 'task': r['task'], 'run': id(r), 'move': move,
                         'reask': 1 if shared else 0, 'y': 1 if nkind == 'requirement' else 0,
                         'named_held': named_held, 'next_named_held': bool(set(nxt) & held[r['task']]),
                         'width0': len(props), 'width1': len(nxt), 'pos': i})
    return rows


def rate(rs):
    return (sum(x['y'] for x in rs) / len(rs), len(rs)) if rs else (float('nan'), 0)


def mh_rd(rows, key):
    """Mantel-Haenszel risk difference re-ask minus new, strata by key; also count strata signs."""
    st = collections.defaultdict(lambda: [[0, 0], [0, 0]])
    for x in rows:
        cell = st[key(x)][x['reask']]
        cell[0] += 1
        cell[1] += x['y']
    num = den = 0.0
    pos = neg = zero = 0
    used = 0
    for k, ((n0, y0), (n1, y1)) in st.items():
        if n0 == 0 or n1 == 0:
            continue
        used += 1
        w = n0 * n1 / (n0 + n1)
        d = y1 / n1 - y0 / n0
        num += w * d
        den += w
        pos += d > 0
        neg += d < 0
        zero += d == 0
    return (num / den if den else float('nan')), used, pos, neg, zero


def twoway_fe(rows, iters=200):
    """LPM y = b*reask + agent FE + task FE, by alternating projections (Frisch-Waugh)."""
    y = [float(x['y']) for x in rows]
    d = [float(x['reask']) for x in rows]

    def demean(v):
        v = list(v)
        for _ in range(iters):
            for key in ('agent', 'task'):
                s = collections.defaultdict(float)
                n = collections.Counter()
                for x, val in zip(rows, v):
                    s[x[key]] += val
                    n[x[key]] += 1
                v = [val - s[x[key]] / n[x[key]] for x, val in zip(rows, v)]
        return v
    yt, dt = demean(y), demean(d)
    b = sum(a * c for a, c in zip(dt, yt)) / sum(a * a for a in dt)
    # cluster-robust SE by task
    res = [a - b * c for a, c in zip(yt, dt)]
    g = collections.defaultdict(float)
    for x, a, e in zip(rows, dt, res):
        g[x['task']] += a * e
    sxx = sum(a * a for a in dt)
    var = sum(v * v for v in g.values()) / (sxx * sxx)
    return b, math.sqrt(var)


def main():
    for race in (49, 50, 51):
        rows = rows_for(race)
        print(f'== race {race}: confused replies in several-item tasks followed by a question: n={len(rows)}')
        for move in ('same prop, same item', 'same prop, other item', 'only new properties'):
            p, n = rate([x for x in rows if x['move'] == move])
            print(f'   {move:24s} n={n:5d} requirement {p:.1%}')
        p1, n1 = rate([x for x in rows if x['reask']])
        p0, n0 = rate([x for x in rows if not x['reask']])
        print(f'   POOLED re-ask {p1:.1%} (n={n1}) vs new {p0:.1%} (n={n0}): diff {p1 - p0:+.1%}')
        for nh in (True, False):
            sub = [x for x in rows if x['named_held'] == nh]
            a, na = rate([x for x in sub if x['reask']])
            b, nb = rate([x for x in sub if not x['reask']])
            print(f'     confused question {"named" if nh else "did not name"} a held-back property: re-ask {a:.1%} (n={na}) vs new {b:.1%} (n={nb}): {a - b:+.1%}')
        for label, key in (('agent', lambda x: x['agent']), ('task', lambda x: x['task']),
                           ('agent x task', lambda x: (x['agent'], x['task']))):
            d, used, pos, neg, zero = mh_rd(rows, key)
            print(f'   MH risk difference within {label:12s}: {d:+.1%} over {used} strata (re-ask better in {pos}, worse in {neg}, equal {zero})')
        b, se = twoway_fe(rows)
        print(f'   two-way FE (agent + task) LPM: re-ask {b:+.1%} (task-clustered SE {se:.1%})')
        per_agent = collections.defaultdict(list)
        for x in rows:
            per_agent[x['agent']].append(x)
        line = []
        for a, rs in sorted(per_agent.items()):
            r1 = [x for x in rs if x['reask']]
            r0 = [x for x in rs if not x['reask']]
            share = len(r1) / len(rs)
            line.append(f'{a[:12]}:{share:.0%} re-ask' + (f' d={rate(r1)[0] - rate(r0)[0]:+.0%}' if r1 and r0 else ''))
        print('   per agent re-ask share and diff:', '; '.join(line))


if __name__ == '__main__':
    main()
