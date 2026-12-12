import pickle, collections, json, sys
eps = pickle.load(open('eps51.pkl', 'rb'))
sets = collections.Counter(); byval = collections.defaultdict(collections.Counter)
for e in eps:
    b = e['body']
    names = set()
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            names.add(c.get('tool_name'))
    # world signature: which family
    fam = 'A' if names & {'queryItems','read','buy','refuseNow','selectionAdd','bagList','sayBuyer'} else ''
    fam += 'B' if names & {'hunt','itemInspect','setToCart','itemsBag','buyItem','passOrder','buyerMessage','listingsLineUp'} else ''
    fam += 'C' if names & {'SearchListings','TechnicalData','HoldSelection','MyItemsSummary','OrderItem','RefuseNow','MessageBuyer','ExploreShelf','DescribeItem'} else ''
    sets[fam] += 1
    byval[e['val'][:8]][fam] += 1
print(sets); print({k: dict(v) for k, v in byval.items()})
tasks = collections.defaultdict(set)
for e in eps: tasks[e['task']].add(e['val'][:8])
print('tasks', len(tasks), collections.Counter(len(v) for v in tasks.values()))
