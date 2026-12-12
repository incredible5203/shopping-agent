"""R3 verification: after a confused reply in a several-item task, the next property question re-asks or moves on.
Two contrasts:
  ANY  : next question shares any property with the confused one (the analysis's and the reviewer's 're-ask');
  SAME : next question shares a property AND names the same item (the plan's literal R3 violation: 'never re-ask the
         same ones'; asking the same property of the next item is R3-compliant 'move to the next item').
Outcome: next reply is a stated requirement.
"""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F5')
import common as C  # noqa: E402


def events(race):
    runs, by, several, held = C.prepare(race)
    ev = []
    for r in runs:
        if not several[r['task']]:
            continue
        for i in range(len(r['pairs']) - 1):
            a0 = r['asked'][i]
            if not a0 or r['cls'][i] != 'confused':
                continue
            a1 = r['asked'][i + 1]
            if not a1:
                continue
            sh = a0 & a1
            i0, i1 = C.item_of(r['pairs'][i][0]), C.item_of(r['pairs'][i + 1][0])
            same_item = (i0 == i1) or bool(i0 & i1)
            move = ('same prop, same item' if same_item else 'same prop, other item') if sh else 'only new properties'
            ev.append({'agent': r['agent'], 'task': r['task'], 'run': id(r), 'pos': i, 'move': move,
                       'any': int(bool(sh)), 'same': int(bool(sh) and same_item),
                       'y': int(r['cls'][i + 1] == 'requirement'),
                       'named_held0': int(bool(a0 & held[r['task']])), 'named_held1': int(bool(a1 & held[r['task']])),
                       'w0': min(len(a0), 4), 'hist': (r['task'],) + tuple((' '.join(m.lower().split()), r['cls'][j])
                                                                          for j, (m, _) in enumerate(r['pairs'][:i + 1]))})
    return ev


def main():
    for race in (49, 50, 51):
        ev = events(race)
        print(f'== race {race}: events n={len(ev)}')
        for mv in ('same prop, same item', 'same prop, other item', 'only new properties'):
            s = [x for x in ev if x['move'] == mv]
            print(f'   {mv:22s} n={len(s):5d} requirement {sum(x["y"] for x in s) / max(1, len(s)):.1%}')
        for dk in ('any', 'same'):
            print(C.report(ev, dk, 'y', f'contrast {dk.upper()} (treated = re-ask)'))
        # treatment variance decomposition
        for dk in ('any', 'same'):
            parts = []
            for name in ('agent', 'task', 'agent+task', 'agent x task'):
                parts.append(f'{name} {C.r2(ev, dk, C.FK[name]):.1%}')
            for cov in ('named_held0', 'w0', 'pos'):
                parts.append(f'{cov} {C.r2(ev, dk, [lambda x, c=cov: x[c]]):.1%}')
            parts.append('task x named_held0 x w0 ' + f"{C.r2(ev, dk, [lambda x: (x['task'], x['named_held0'], x['w0'])]):.1%}")
            parts.append('hist ' + f"{C.r2(ev, dk, [lambda x: x['hist']]):.1%}")
            print(f'   R2 of treatment {dk.upper()} explained by: ' + '; '.join(parts))
        # per-agent share
        per = collections.defaultdict(list)
        for x in ev:
            per[x['agent']].append(x['any'])
        sh = sorted((sum(v) / len(v), a, len(v)) for a, v in per.items())
        print('   per-agent ANY re-ask share: min %.0f%% (%s, n=%d), max %.0f%% (%s, n=%d), pooled %.1f%%' % (
            100 * sh[0][0], sh[0][1], sh[0][2], 100 * sh[-1][0], sh[-1][1], sh[-1][2], 100 * sum(x['any'] for x in ev) / len(ev)))
        # history-matched pairs
        hm = collections.defaultdict(list)
        for x in ev:
            hm[x['hist']].append(x)
        stat = collections.Counter()
        diffs = collections.defaultdict(list)
        for h, xs in hm.items():
            for a in range(len(xs)):
                for b in range(a + 1, len(xs)):
                    w = 'within' if xs[a]['agent'] == xs[b]['agent'] else 'across'
                    if xs[a]['any'] == xs[b]['any']:
                        stat[w + ' concordant'] += 1
                    else:
                        stat[w + ' discordant'] += 1
                        re_, nw = (xs[a], xs[b]) if xs[a]['any'] else (xs[b], xs[a])
                        diffs[w].append(re_['y'] - nw['y'])
        print('   history-matched pairs: ' + ', '.join(f'{k} {v}' for k, v in sorted(stat.items())) +
              ''.join(f'; {w} mean diff re-ask minus new {sum(v) / len(v):+.2f} (n={len(v)}, +{sum(1 for z in v if z > 0)} -{sum(1 for z in v if z < 0)})'
                      for w, v in sorted(diffs.items()) if v))
        nh = sum(1 for xs in hm.values() if len(xs) >= 2)
        print(f'   histories shared by >=2 events: {nh}; events in them {sum(len(xs) for xs in hm.values() if len(xs) >= 2)}')


if __name__ == '__main__':
    main()
