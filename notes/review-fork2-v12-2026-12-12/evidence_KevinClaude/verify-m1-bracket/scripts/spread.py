import pickle, collections, re, sys
def key(t):
    return ' '.join(str(t or '').lower().split())
for race in (49, 50, 51):
    runs = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/data/race{race}.pkl', 'rb'))
    tasks = collections.defaultdict(set); cnt = collections.Counter(); orig = {}
    for r in runs:
        for m, rep in r['pairs']:
            if rep:
                k = key(rep); tasks[k].add(r['task']); cnt[k] += 1; orig[k] = rep
    for th in (3, 5, 10):
        g = [k for k in tasks if len(tasks[k]) >= th]
        print('race', race, 'distinct replies', len(tasks), f'spread>={th}:', len(g), 'covering', sum(cnt[k] for k in g), 'of', sum(cnt.values()), 'replies')
    pickle.dump({'tasks': {k: len(v) for k, v in tasks.items()}, 'cnt': cnt, 'orig': orig}, open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/data/spread{race}.pkl', 'wb'))
