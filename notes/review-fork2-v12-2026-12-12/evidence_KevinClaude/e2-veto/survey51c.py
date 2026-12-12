import pickle, collections, json, sys
eps = pickle.load(open('eps51.pkl', 'rb'))
co = collections.defaultdict(collections.Counter)
for e in eps:
    b = e['body']
    names = set()
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            names.add(c.get('tool_name'))
    for n in names:
        for m in names: co[n][m] += 1
allnames = sorted(co)
# cluster by co-occurrence
clusters = []
for n in allnames:
    placed = False
    for cl in clusters:
        if any(co[n][m] > 0 for m in cl): cl.add(n); placed = True; break
    if not placed: clusters.append({n})
for cl in clusters: print(sorted(cl))
# task -> world family
tw = collections.defaultdict(collections.Counter)
for e in eps:
    names = {c.get('tool_name') for s in e['body'].get('interaction') or [] for c in s.get('calls') or []}
    tw[e['task']][tuple(sorted(i for i, cl in enumerate(clusters) if names & cl))] += 1
print(collections.Counter(tuple(sorted(v)) for v in tw.values()))
