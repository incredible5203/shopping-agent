import pickle, collections, sys
eps = pickle.load(open(sys.argv[1], 'rb'))
print('no body', sum(1 for e in eps if e['body'] is None))
by = collections.Counter((e['name'], e['val'][:8]) for e in eps)
pas = collections.Counter((e['name'], e['val'][:8]) for e in eps if e['body'] and e['body']['passed'])
for k in sorted(by): print(k, by[k], pas[k])
# termination codes / end reasons
print(collections.Counter((e['body']['termination_code'], e['body'].get('end_reason')) for e in eps if e['body']))
