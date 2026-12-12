import pickle, collections, json, sys
eps = pickle.load(open('eps51.pkl', 'rb'))
tools = collections.Counter(); argk = collections.defaultdict(collections.Counter); obsk = collections.defaultdict(collections.Counter)
term = collections.Counter()
for e in eps:
    b = e['body']
    term[(b['termination_code'], b['passed'])] += 1
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            tn = c.get('tool_name'); tools[tn] += 1
            argk[tn][tuple(sorted((c.get('args') or {}).keys()))] += 1
            o = c.get('observation')
            obsk[tn][tuple(sorted(o.keys()))[:8] if isinstance(o, dict) else type(o).__name__] += 1
print(term)
for t, n in tools.most_common():
    print(n, t, dict(argk[t].most_common(3)), '| obs', list(obsk[t].most_common(3)))
