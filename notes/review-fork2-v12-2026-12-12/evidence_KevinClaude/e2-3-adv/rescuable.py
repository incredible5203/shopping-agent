import sys, pickle, collections
def klass(ACC, FAIL, t, i): return 'accepted' if i in ACC.get(t, ()) else 'failed-only' if i in FAIL.get(t, ()) else 'never ordered'
for R in (49, 50, 51):
    rows = pickle.load(open(f'slim{R}.pkl', 'rb'))
    FC = {(r['task'], r['agent'], r['run']): r['b']['fail'] for r in rows if r['b']}
    pd = collections.Counter(r['b']['task_id'] for r in rows if r['b'] and r['b']['passed'] and r['b']['term'] == 'declined')
    ACC, FAIL, PC = pickle.load(open(f'acc{R}.pkl', 'rb'))
    res = pickle.load(open(f'swaps{R}.pkl', 'rb'))
    c = collections.Counter(); per_task_loss = collections.Counter(); ex = []
    for passed, lab, lab20, info, rec, rec20 in res:
        t = info[0]
        if passed:
            end = rec.get('end')
            if end in ('declined', 'held, then declined') or (end in ('swap', 'proven bought') and not all(i in ACC.get(t, ()) for i in rec['after'])):
                per_task_loss[t] += 1
            continue
        fc = FC[(t, info[1], info[2])]
        end = rec.get('end')
        if end in ('swap', 'proven bought'):
            new = [i for i in rec['after'] if i not in rec['before']]
            out = 'swap->' + '/'.join(sorted({klass(ACC, FAIL, t, i) for i in new}))
        else:
            out = end + (' [decline-correct task]' if pd[t] and not ACC.get(t) else '')
        c[(fc, out)] += 1
        if fc != 'process_requirement_missed': ex.append((t, info[1], info[2], fc, out))
    print('==== race', R, 'failed firings by failure category and veto outcome (inferred steps)')
    for k, v in sorted(c.items()): print('    ', k, v)
    print('   possible losses on passing orders, per task:', dict(per_task_loss.most_common()))
    for x in ex: print('     non-process failure:', x)
