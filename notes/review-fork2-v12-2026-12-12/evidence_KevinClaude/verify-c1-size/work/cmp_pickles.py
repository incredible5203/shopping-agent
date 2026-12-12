import pickle, collections
for race in (49, 50, 51):
    mine = pickle.load(open(f'raw{race}.pkl', 'rb'))
    theirs = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    tr = theirs['runs']
    print(race, 'mine', len(mine), 'theirs', len(tr), 'keys', sorted(tr[0].keys()))
    # match on (agent, task, pairs)
    a = collections.Counter((r['agent'], r['task'], tuple(r['pairs'])) for r in mine)
    b = collections.Counter((r['agent'], r['task'], tuple(tuple(p) for p in r['pairs'])) for r in tr)
    print('   identical multiset:', a == b, 'only mine', sum((a - b).values()), 'only theirs', sum((b - a).values()))
    print('   agents', collections.Counter(r['agent'] for r in mine).most_common(40))
