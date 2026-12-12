import pickle, collections, json, sys
eps = pickle.load(open('eps51.pkl', 'rb'))
want = {'setToCart','bagList','HoldSelection','MyItemsSummary','selectionAdd','itemsBag','buy','buyItem','OrderItem','RefuseNow','refuseNow','passOrder','read','TechnicalData','DescribeItem','itemInspect','listingsLineUp','queryItems','hunt','SearchListings','ExploreShelf'}
shown = collections.Counter()
for e in eps:
    if e['agent'] != 'train': continue
    for s in e['body'].get('interaction') or []:
        for c in s.get('calls') or []:
            tn = c.get('tool_name')
            if tn in want and shown[tn] < 1:
                shown[tn] += 1
                print('==', tn, 'args', json.dumps(c.get('args'))[:300])
                print('   obs', json.dumps(c.get('observation'))[:900])
