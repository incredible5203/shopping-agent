import pickle, sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import labels as L
race = int(sys.argv[1])
d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
c = collections.Counter(); cls = {}
for r in d['runs']:
    for x in r['msgs']:
        if x['spread'] >= 5:
            k = L.k(x['reply'])
            c[k] += 1; cls[k] = L.cls(x)
by = collections.defaultdict(list)
for k, n in c.items():
    by[cls[k]].append((n, k))
for cl in sorted(by):
    print('#####', cl, len(by[cl]), 'texts', sum(n for n, _ in by[cl]), 'uses')
    for n, k in sorted(by[cl], reverse=True):
        print(f'  {n:4d}  {k[:170]}')
