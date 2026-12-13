import pickle, sys
def norm(x):
    if isinstance(x, dict):
        return {k: norm(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [norm(v) for v in x]
    if isinstance(x, set):
        return sorted(map(repr, x))
    return x
for R in (49, 50, 51):
    for p in ('needs', 'parsed'):
        a = pickle.load(open(f'work/race{R}/{p}{R}.pkl', 'rb'))
        b = pickle.load(open(f'../gen/work/race{R}/{p}{R}.pkl', 'rb'))
        print(R, p, 'equal' if norm(a) == norm(b) else 'DIFF')
        if norm(a) != norm(b) and p == 'needs':
            ks = [k for k in a if norm(a[k]) != norm(b.get(k))]
            print('  differing keys', len(ks), ks[:3])
            for k in ks[:2]:
                print('   mine', a[k]); print('   gen ', b.get(k))
        if norm(a) != norm(b) and p == 'parsed':
            for i, (x, y) in enumerate(zip(a, b)):
                if norm(x) != norm(y):
                    print('  part', i, type(x), len(x) if hasattr(x, '__len__') else '', len(y) if hasattr(y, '__len__') else '')
                    if isinstance(x, dict):
                        d = [k for k in set(x) | set(y) if norm(x.get(k)) != norm(y.get(k))]
                        print('   ', len(d), d[:3])
                        for k in d[:3]:
                            print('    mine', x.get(k)); print('    gen ', y.get(k))
