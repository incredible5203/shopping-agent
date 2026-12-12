import sys, pickle, collections
def klass(ACC, FAIL, t, i): return 'accepted' if i in ACC.get(t, ()) else 'failed-only' if i in FAIL.get(t, ()) else 'never ordered'
tot = collections.Counter()
for R in (49, 50, 51):
    ACC, FAIL, PC = pickle.load(open(f'acc{R}.pkl', 'rb'))
    res = pickle.load(open(f'swaps{R}.pkl', 'rb'))
    rows = pickle.load(open(f'slim{R}.pkl', 'rb'))
    pd = collections.Counter(r['b']['task_id'] for r in rows if r['b'] and r['b']['passed'] and r['b']['term'] == 'declined')
    agree = collections.Counter()
    print('==== race', R)
    for which in (4, 5):
        c = collections.Counter()
        for passed, lab, lab20, info, rec, rec20 in res:
            r = rec if which == 4 else rec20
            t = info[0]
            end = r.get('end', r['path'])
            if end in ('swap', 'proven bought'):
                new = [i for i in r['after'] if i not in r['before']]
                dropped = [i for i in r['before'] if i not in r['after']]
                cls = sorted({klass(ACC, FAIL, t, i) for i in new})
                allacc = all(i in ACC.get(t, ()) for i in r['after'])
                lines_ok = len(r['after']) >= len(r['before'])
                key = f"{r['path']}:{end} new={'/'.join(cls) or '-'}{' ALLACC' if allacc else ''}{'' if lines_ok else ' FEWER-LINES'}"
            else:
                key = f"{r['path']}:{end}"
                if end in ('declined', 'held, then declined') and not passed:
                    key += ' (decline-correct task)' if (pd[t] and not ACC.get(t)) else ' (task needs an order)' if ACC.get(t) else ' (nobody passed)'
            c[('PASS' if passed else 'FAIL', key)] += 1
            if which == 4:
                # agreement with field_own label
                agree[(lab, key)] += 1
        print('  ', 'inferred steps left' if which == 4 else 'with 20 steps left')
        for k, v in sorted(c.items()): print('     ', k, v)
