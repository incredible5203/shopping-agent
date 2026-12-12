"""Most common generic replies to stacked (2+ properties) questions in several-item tasks, with their class."""
import collections, pickle, sys
for race in (49, 50, 51):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    runs, shape = d['runs'], d['shape']
    c = collections.Counter(); kinds = collections.Counter()
    ex = {}
    for r in runs:
        if shape[r['task']] <= 1:
            continue
        for x in r['msgs']:
            if len(x['asked']) >= 2:
                kinds[x['kind']] += 1
                if x['spread'] >= 5:
                    k = (x['kind'], x['reply'].strip()[:150])
                    c[k] += 1
    tot = sum(kinds.values())
    print(f'== race {race}: replies to stacked questions in several-item tasks: {tot}; ' + ', '.join(f'{k} {v} ({v/tot:.0%})' for k, v in kinds.most_common()))
    for (k, t), v in c.most_common(45):
        print(f'   {v:4d} {k:14s} {t}')
