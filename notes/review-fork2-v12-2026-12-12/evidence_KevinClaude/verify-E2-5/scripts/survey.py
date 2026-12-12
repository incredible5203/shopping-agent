import pickle, json, collections
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/eps.pkl','rb'))
names = collections.Counter()
argk = collections.defaultdict(collections.Counter)
obsk = collections.defaultdict(collections.Counter)
last = collections.Counter()
for e in eps:
    b = e['body']
    calls = [c for s in b['interaction'] for c in s['calls']]
    for c in calls:
        n = c['tool_name']; names[n] += 1
        argk[n][tuple(sorted((c.get('args') or {}).keys()))] += 1
        o = c.get('observation')
        obsk[n][tuple(sorted(o.keys())) if isinstance(o, dict) else type(o).__name__] += 1
    if calls: last[calls[-1]['tool_name']] += 1
print(len(names))
for n, k in names.most_common():
    print(n, k, dict(argk[n].most_common(3)), dict(obsk[n].most_common(4)))
print('last:', last.most_common(40))
