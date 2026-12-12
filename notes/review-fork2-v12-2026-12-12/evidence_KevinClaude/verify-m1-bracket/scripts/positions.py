import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/scripts')
import core
def fmt(c):
    n = sum(c.values())
    return f'n={n:5d}  ' + ', '.join(f'{a} {b/n:.0%}' for a, b in c.most_common(5)) if n else 'n=0'
FIRST_ONLY = '--first-clause' in sys.argv
for race in (49, 50, 51):
    runs, shape, held, vocab = core.load(race)
    tab = collections.defaultdict(collections.Counter)
    for r in runs:
        sh = 'several' if shape[r['task']] > 1 else 'one-item'
        for x in r['msgs']:
            props = x['asked']
            if FIRST_ONLY:
                # first what/which clause only
                q = str(x['m']).split('?')[0]
                cut = q.lower().find(', and what')
                props = core.parse(q[:cut] if cut > 0 else q)
            if len(props) < 2:
                continue
            pos = [i for i, p in enumerate(props) if p in held[r['task']]]
            if not pos:
                k = 'stack, no held-back'
            elif len(pos) >= 2:
                k = 'stack, 2+ held-back, first at ' + ('1' if pos[0] == 0 else 'later')
            else:
                k = 'stack, 1 held-back at ' + ('1' if pos[0] == 0 else 'later')
            c = x['cls']
            if c == 'requirement':
                hit = [i for i in pos if props[i] in x['said']]
                c = 'answered first listed' if hit and hit[0] == 0 else ('answered a later one' if hit else 'requirement other')
            tab[(sh, k)][c] += 1
    print(f'== race {race}' + (' (first clause only)' if FIRST_ONLY else ''))
    for k in sorted(tab):
        print(f'   {k[0]:8s} {k[1]:36s} ' + fmt(tab[k]))
