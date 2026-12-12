import sys, pickle, collections
R = int(sys.argv[1]); T = sys.argv[2]
rows = pickle.load(open(f'slim{R}.pkl', 'rb'))
ACC, FAIL, PC = pickle.load(open(f'acc{R}.pkl', 'rb'))
c = collections.Counter((r['b']['passed'], r['b']['term'], r['b']['fail']) for r in rows if r['b'] and r['b']['task_id'] == T)
print('task', T, 'outcomes:', dict(c))
print('accepted listings:', sorted(ACC.get(T, ())), '\nfailed-order listings:', len(FAIL.get(T, ())))
res = pickle.load(open(f'swaps{R}.pkl', 'rb'))
for passed, lab, lab20, info, rec, rec20 in res:
    if info[0] != T: continue
    sw = rec.get('swaps') or ''
    print(' ', 'PASS' if passed else 'FAIL', info[1:4], rec['path'], rec.get('end'), 'ruled:', [(x[0], x[2][:50]) for x in rec['ruled']] if isinstance(rec['ruled'], list) else rec['ruled'],
          'items:', [(i[0], i[2], i[3]) for i in rec['items']], 'swap:', sw, '| new:', [i for i in rec.get('after', {}) if i not in rec.get('before', {})])
