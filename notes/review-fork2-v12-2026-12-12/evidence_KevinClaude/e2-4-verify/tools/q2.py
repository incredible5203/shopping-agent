import pickle, collections, sys
eps = pickle.load(open(sys.argv[1], 'rb'))
tasks = sys.argv[2].split(',')
for t in tasks:
    rows = [e for e in eps if e['task'] == t]
    sc = collections.Counter(e['body']['step_count'] for e in rows)
    print(t, 'max', max(sc), 'top', sorted(sc.items(), reverse=True)[:6])
    for e in sorted(rows, key=lambda e: -e['body']['step_count'])[:12]:
        b = e['body']
        print('   ', e['name'], e['val'][:8], b['step_count'], b['tool_call_count'], b['termination_code'], b['end_reason'], b['passed'], b['failure_category'], 'last interaction step', b['interaction'][-1]['step_index'] if b['interaction'] else None)
