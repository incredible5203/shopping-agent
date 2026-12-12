"""two_points.py's table (questions naming 1 vs 2+ held-back properties), split by task shape, with hand-labelled
generic replies; plus the reply to 2+ named by whether the first listed property is held back."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import labels as L
for race in (49, 50, 51):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    out = collections.defaultdict(collections.Counter)
    for r in d['runs']:
        t = r['task']; held = d['held'][t]
        shape = 'several' if d['shape'][t] > 1 else 'one-item'
        for x in r['msgs']:
            named = [p for p in x['asked'] if p in held]
            if not named:
                continue
            kind = L.cls(x)
            if kind == 'requirement':
                kind = 'revealed one of them' if x['props'] & set(named) else 'revealed another'
            k = (shape, 'one named' if len(named) == 1 else '2+ named')
            out[k][kind] += 1
            out[(shape, 'all')][kind] += 1
    print('== race', race)
    for k in sorted(out):
        c = out[k]; n = sum(c.values())
        print(f'   {k[0]:8s} {k[1]:10s} n={n:5d}  ' + ', '.join(f'{a} {b/n:.0%}' for a, b in c.most_common(6)))
