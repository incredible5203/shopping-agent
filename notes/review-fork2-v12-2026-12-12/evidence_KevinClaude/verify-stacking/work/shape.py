import pickle, collections, statistics
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'
for race in (49, 50, 51):
    runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    mine = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['term'] == 'placed_order' and r['order'])
        mine[t] = sizes.most_common(1)[0][0] if sizes else 0
    theirs = pickle.load(open(f'{W}race{race}.pkl', 'rb'))['shape']
    agree = sum((mine[t] > 1) == (theirs.get(t, 0) > 1) for t in mine)
    print(race, 'several mine', sum(v > 1 for v in mine.values()), 'theirs', sum(v > 1 for v in theirs.values()), 'agree on several/one', agree, 'of', len(mine))
    dis = [(t, mine[t], theirs.get(t)) for t in mine if (mine[t] > 1) != (theirs.get(t, 0) > 1)]
    print('   disagreements', dis[:10])
    # steps stats
    nmsg = collections.Counter((r['steps'][i][1] is None) for r in runs for i in range(len(r['steps'])))
    print('   steps with no reply', nmsg)
