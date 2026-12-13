import pickle, collections
runs = pickle.load(open('s52.pkl','rb'))
c=collections.Counter((r['world'][:6], len(r['cart'])) for r in runs if r['passed'])
print('passing order sizes', sorted(c.items()))
for ag in ('train','sasu_v8','Curlew2'):
    g=[r for r in runs if r['agent']==ag]
    print(ag, sum(r['passed'] for r in g), len(g), {w: sum(r['passed'] for r in g if r['world']==w) for w in sorted({r['world'] for r in g})})
    print('   validators', collections.Counter(r['validator'][:6] for r in g))
# records parsed
n=collections.Counter()
for r in runs:
    n[(r['world'][:6], bool(any(v['kv'] for v in r['records'].values())))]+=1
print(n)
