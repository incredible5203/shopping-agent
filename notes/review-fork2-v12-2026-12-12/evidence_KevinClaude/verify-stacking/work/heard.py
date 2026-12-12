"""'Held-back heard' share, first stacked minus first single: my parser and my shape, reviewer's heard/held sets (joined by run content)."""
import pickle, collections, sys
sys.path.insert(0, '.')
from stats import mean, t_ci, boot, mh_rd
from firstq import compare, show, prep
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'
for race in (49, 50, 51):
    runs, S, by, reqtask = prep(race)
    theirs = pickle.load(open(f'{W}race{race}.pkl', 'rb'))
    idx = collections.defaultdict(list)
    for x in theirs['runs']:
        idx[(x['agent'], x['task'], tuple(m for m, _ in x['pairs']), x['passed'])].append(x)
    miss = 0
    for r in runs:
        k = (r['agent'], r['task'], tuple(m for m, _ in r['steps']), r['passed'])
        c = idx.get(k)
        if c: r['heard'] = c[0]['heard']
        else: r['heard'] = None; miss += 1
    held = {t: theirs['held'].get(t, set()) for t in by}
    tasks = [t for t in by if S[t] > 1 and held[t]]
    nc = {r['agent'] for r in runs} - {'cruz'}
    out = lambda r: len((r['heard'] or set()) & held[r['task']]) / len(held[r['task']])
    print(f'== race {race}: unmatched runs {miss}')
    show('heard share: first stacked - first single, no cruz', compare(by, tasks, lambda r: r['agent'] in nc and r['fw'] >= 2 and r['heard'] is not None, lambda r: r['agent'] in nc and r['fw'] == 1 and r['heard'] is not None, outcome=out))
