import pickle, collections, re, random, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
def key(t): return re.sub(r'\s+', ' ', str(t or '').strip().lower())
race = int(sys.argv[1]); ntasks = int(sys.argv[2])
runs = pickle.load(open(f'{C}/runs{race}.pkl', 'rb'))
spread = collections.defaultdict(set)
for r in runs:
    for m, rep in r['pairs']:
        spread[key(rep)].add(r['task'])
by = collections.defaultdict(list)
for r in runs: by[r['task']].append(r)
def size(g):
    c = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    return c.most_common(1)[0][0] if c else 0
random.seed(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
sev = [t for t, g in by.items() if size(g) > 1]
for t in random.sample(sev, ntasks):
    g = by[t]
    print('=== task', t, 'items', size(g), 'runs', len(g), 'passed', sum(r['passed'] for r in g))
    c = collections.Counter()
    for r in g:
        for m, rep in r['pairs']:
            if len(spread[key(rep)]) < 3:
                c[key(rep)] += 1
    for k, n in c.most_common():
        print(f'   {n:3d}  {k[:250]}')
