import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/scripts')
import core
def fmt(c):
    n = sum(c.values())
    return f'n={n:5d}  ' + ', '.join(f'{a} {b/n:.0%}' for a, b in c.most_common(6)) if n else 'n=0'
for race in (49, 50, 51):
    runs, shape, held, vocab = core.load(race)
    out = collections.defaultdict(collections.Counter)
    for r in runs:
        sh = 'several' if shape[r['task']] > 1 else 'one-item'
        for x in r['msgs']:
            named = [p for p in x['asked'] if p in held[r['task']]]
            if not named:
                continue
            c = x['cls']
            if c == 'requirement':
                c = 'revealed one of them' if x['said'] & set(named) else 'revealed another'
            k = 'one named' if len(named) == 1 else '2+ named'
            out[(sh, k)][c] += 1
            out[('all', k)][c] += 1
    print(f'== race {race}  (tasks: {sum(1 for t in shape if shape[t]>1)} several, {sum(1 for t in shape if shape[t]<=1)} one-item/unknown)')
    for k in [('all', 'one named'), ('all', '2+ named'), ('one-item', 'one named'), ('one-item', '2+ named'), ('several', 'one named'), ('several', '2+ named')]:
        print(f'   {k[0]:8s} {k[1]:10s} ' + fmt(out[k]))
