"""Replies by number of held-back properties named and the position of the first one, one-item and several-item tasks
(property level), per race. Shows where pacing happens and what a two-held-back question gets."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import labels as L
import subjects as SB

for race in (49, 50, 51):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    tab = collections.defaultdict(collections.Counter)
    for r in d['runs']:
        t = r['task']; held = d['held'][t]
        shape = 'several' if d['shape'][t] > 1 else 'one-item'
        for x in r['msgs']:
            q = SB.parse_q(x['m'])
            if not q:
                continue
            props, _ = q
            w = len(props)
            if w < 2:
                continue
            pos = [i for i, p in enumerate(props) if p in held]
            if not pos:
                key = 'no held-back named'
            elif len(pos) >= 2:
                key = '2+ held-back, first at ' + ('position 1' if pos[0] == 0 else 'later')
            else:
                key = '1 held-back at ' + ('position 1' if pos[0] == 0 else 'later')
            c = L.cls(x)
            if c == 'requirement':
                said = x['props']
                hit = [i for i in pos if props[i] in said]
                c = ('answered: first listed' if hit and hit[0] == 0 else 'answered: a later one' if hit else 'requirement (other)')
            tab[(shape, key)][c] += 1
    print(f'== race {race}: stacked questions (2+ properties)')
    for k in sorted(tab):
        c = tab[k]; n = sum(c.values())
        print(f'   {k[0]:8s} {k[1]:38s} n={n:5d}  ' + ', '.join(f'{a} {b/n:.0%}' for a, b in c.most_common(5)))
