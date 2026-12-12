import sys, pickle, collections
for R in (49, 50, 51):
    rows = pickle.load(open(f'slim{R}.pkl', 'rb'))
    FC = {(r['task'], r['agent'], r['run']): r['b']['fail'] for r in rows if r['b']}
    ACC, FAIL, PC = pickle.load(open(f'acc{R}.pkl', 'rb'))
    allfc = collections.Counter(r['b']['fail'] for r in rows if r['b'] and not r['b']['passed'] and r['b']['term'] == 'placed_order')
    res = pickle.load(open(f'swaps{R}.pkl', 'rb'))
    c = collections.Counter(); tasks = collections.defaultdict(collections.Counter)
    for passed, lab, lab20, info, rec, rec20 in res:
        if passed: continue
        end = rec.get('end')
        if end in ('swap', 'proven bought'):
            new = [i for i in rec['after'] if i not in rec['before']]
            cls = 'never ordered' if all(i not in ACC.get(info[0], ()) and i not in FAIL.get(info[0], ()) for i in new) else 'other'
            if cls == 'never ordered':
                c[FC[(info[0], info[1], info[2])]] += 1; tasks[info[0]][FC[(info[0], info[1], info[2])]] += 1
    print('race', R, 'failed firings with swaps to never-ordered listings, by failure category:', dict(c))
    for t, cc in tasks.items(): print('     ', t, dict(cc), 'task passes by order:', len(PC.get(t, [])))
    print('   all failed placed orders by category:', dict(allfc))
