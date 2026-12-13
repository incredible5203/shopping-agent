import pickle, collections
rows = []
for R in (49, 50, 51):
    rows += pickle.load(open(f'out/pop2_{R}.pkl', 'rb'))
print('pairs', len(rows))
# sanity: strict same in both versions?
print('strict differs between versions:', sum(r['v13'][0] != r['v14'][0] for r in rows))
# eligible for silent_hold = not strict and silent_on
el13 = lambda r: (not r['v13'][0]) and r['v13'][1]
el14 = lambda r: (not r['v14'][0]) and r['v14'][1]
print('silent_on v14 True where v13 False (should be 0):', sum(r['v14'][1] and not r['v13'][1] for r in rows))
f1 = [r for r in rows if el13(r) and not el14(r)]
print('F1 acts (eligible v13, not v14):', len(f1), ' raw silent_on diff:', sum(r['v13'][1] != r['v14'][1] for r in rows))
byw = collections.Counter((r['race'], r['family']) for r in f1)
print('per world:', dict(byw))
tr = collections.Counter((r['race'], r['family'], r['task'], r['line'], r['need'], r['accepted']) for r in f1)
print('distinct (task,line,need):', len(tr))
for k, v in sorted(tr.items()):
    pas = sum(1 for r in f1 if (r['race'], r['family'], r['task'], r['line'], r['need'], r['accepted']) == k and r['passed'])
    print('  ', v, 'passed', pas, k)
print('passing triples:', sum(r['passed'] for r in f1), 'on accepted line:', sum(r['accepted'] for r in f1))
print('worlds with F1 acting on an accepted line:', sorted({(r['race'], r['family']) for r in f1 if r['accepted']}))
print('worlds in data:', sorted({(r['race'], r['family']) for r in rows}))
print('v13 eligible:', sum(map(el13, rows)), 'v14 eligible:', sum(map(el14, rows)))
rem = [r for r in rows if el14(r)]
print('v14 still eligible, line not in full (rows only):', sum(not r['v14'][2] for r in rem), 'with no fact block:', sum(not r['v14'][4] for r in rem))
print('v14 still eligible, not-in-full and no block:', sum((not r['v14'][2]) and (not r['v14'][4]) for r in rem))
tr2 = collections.Counter((r['race'], r['task'], r['line'], r['need'], r['accepted'], r['v14'][2]) for r in rem if not r['v14'][2])
for k, v in sorted(tr2.items()): print('    unread', v, k)
