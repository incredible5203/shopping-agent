import collections, pickle, random, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
for race in (49, 50, 51):
    runs, tasks = pickle.load(open(f'{C.CACHE}/asks{race}.pkl', 'rb'))
    un = collections.Counter(); ex = collections.defaultdict(list)
    for r in runs:
        for (m, rep), a in zip(r['pairs'], r['asks']):
            if not a:
                un[r['agent']] += 1
                ex[r['agent']].append(m)
    print('== race', race, dict(un.most_common()))
    rnd = random.Random(1)
    for ag, n in un.most_common(6):
        for m in rnd.sample(ex[ag], min(3, len(ex[ag]))):
            print(f'   {ag[:12]:12s} | {m[:200]}')
