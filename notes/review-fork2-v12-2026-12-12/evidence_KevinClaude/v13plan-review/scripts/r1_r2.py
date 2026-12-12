"""R1 (after a pacing reply ask the first property alone) and R2 (breadth: the second message names another item than
the first) in several-item tasks, pooled and with agent + task fixed effects.

R1 decision: after a pacing reply to a stacked question, the next question is
  'first alone'   : one property, the first of the paced question's properties
  'other alone'   : one property, another of the paced question's properties
  'new alone'     : one property not in the paced question
  'stacked again' : two or more properties
Outcome: the next reply is a stated requirement.
R2 decision (runs with >= 2 questions): the second question names another item than the first (breadth) or the same
item (depth); item = content words of '... for the <item>?' / a leading 'For the <item>,'. Outcome: share of the task's
held-back properties the run heard; and pass.
"""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/scripts')
import common as C  # noqa: E402
import r3_reask as R  # noqa: E402


def fe(rows, dkey, ykey):
    rr = [dict(x, reask=x[dkey], y=x[ykey]) for x in rows]
    return R.twoway_fe(rr)


def main():
    for race in (49, 50, 51):
        runs, by, vocab, size, held, spread = C.prepare(race)
        r1 = []
        r2 = []
        for r in runs:
            if size[r['task']] != 'several':
                continue
            pairs = r['pairs']
            qs = []
            for i, (m, rep) in enumerate(pairs):
                props = C.P.asked_properties(m)
                kind = r['classes'][i][0]
                if props:
                    qs.append((i, m, props, kind))
                if i + 1 < len(pairs) and kind == 'pacing' and len(props) >= 2:
                    nxt = C.P.asked_properties(pairs[i + 1][0])
                    if not nxt:
                        continue
                    first = C.P.asked_properties(m)
                    # asked_properties returns a set; recover order from the text
                    order = [p.strip() for p in __import__('re').split(r',| or ', __import__('re').search(r'(?:what|which) (.+?) (?:would you like|should|do you)', m.split('?')[0].lower()).group(1)) if p.strip()]
                    if len(nxt) >= 2:
                        move = 'stacked again'
                    elif order and next(iter(nxt)) == order[0]:
                        move = 'first alone'
                    elif nxt & set(order):
                        move = 'other alone'
                    else:
                        move = 'new alone'
                    r1.append({'agent': r['agent'], 'task': r['task'], 'move': move,
                               'first': 1 if move == 'first alone' else 0,
                               'y': 1 if r['classes'][i + 1][0] == 'requirement' else 0})
            if len(qs) >= 2 and held[r['task']]:
                w0, w1 = C.item_words(qs[0][1]), C.item_words(qs[1][1])
                if w0 and w1:
                    breadth = 0 if (w0 & w1) else 1
                    share = len(r['heard'] & held[r['task']]) / len(held[r['task']])
                    r2.append({'agent': r['agent'], 'task': r['task'], 'breadth': breadth, 'share': share,
                               'pass': 1 if r['passed'] else 0})
        print(f'== race {race}')
        for move in ('first alone', 'other alone', 'new alone', 'stacked again'):
            p, n = R.rate([x for x in r1 if x['move'] == move])
            print(f'   R1 after a pacing reply -> {move:13s} n={n:4d} requirement {p:.1%}')
        if r1 and any(x['first'] for x in r1) and any(not x['first'] for x in r1):
            b, se = fe(r1, 'first', 'y')
            print(f'   R1 first-alone vs any other next question, agent+task FE: {b:+.1%} (SE {se:.1%})')
        nb = sum(x['breadth'] for x in r2)
        a1 = sum(x['share'] for x in r2 if x['breadth']) / max(1, nb)
        a0 = sum(x['share'] for x in r2 if not x['breadth']) / max(1, len(r2) - nb)
        p1 = sum(x['pass'] for x in r2 if x['breadth']) / max(1, nb)
        p0 = sum(x['pass'] for x in r2 if not x['breadth']) / max(1, len(r2) - nb)
        print(f'   R2 runs: breadth {nb}, depth {len(r2) - nb}; held-back share heard {a1:.1%} vs {a0:.1%} ({a1 - a0:+.1%}); pass {p1:.1%} vs {p0:.1%}')
        b, se = fe(r2, 'breadth', 'share')
        b2, se2 = fe(r2, 'breadth', 'pass')
        print(f'   R2 breadth, agent+task FE: held-back share {b:+.1%} (SE {se:.1%}); pass {b2:+.1%} (SE {se2:.1%})')
        per = collections.defaultdict(lambda: [0, 0])
        for x in r2:
            per[x['agent']][x['breadth']] += 1
        print('   R2 breadth share by agent:', '; '.join(f'{a[:10]} {v[1] / max(1, sum(v)):.0%}' for a, v in sorted(per.items())))


if __name__ == '__main__':
    main()
