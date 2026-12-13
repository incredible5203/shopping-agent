"""Details from fires<RACE>.pkl: per removed passed-order fire, agents/runs/left/targets and whether targets were
bought by passing or only failing runs of the task; steps-left distribution of field and train final buys."""
import sys, pickle, collections, statistics
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
W = '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev-verify/work/'
for race in (49, 50, 51):
    res = pickle.load(open(f'{W}race{race}/fires{race}.pkl', 'rb'))
    eps = pickle.load(open(f'{W}race{race}/eps{race}.pkl', 'rb'))
    ACC = collections.defaultdict(set); FAIL = collections.defaultdict(set)
    for e in eps:
        b = e['body']
        if not b or b['termination_code'] != 'placed_order':
            continue
        calls = E.calls_of(b); k = E.final_buy(calls)
        if k is None:
            continue
        (ACC if b['passed'] else FAIL)[b['task_id']] |= set(E.cart_at(calls, k))
    print(f'== race {race}')
    for x in res:
        a = x['r'][('v13', '20')]; b = x['r'][('v14', '20')]
        if x['passed'] and a and a[0] and not (b and b[0]):
            tg = [(t, 'ACC' if t in ACC[x['task']] else ('FAILONLY' if t in FAIL[x['task']] else 'unbought')) for t in a[2]]
            print('  ', x['task'], x['agent'], x['run'], 'left', x['left'], 'moved', a[1], 'targets', tg, 'need', a[0][0][1])
    lefts = [x['left'] for x in res]
    tr = [x['left'] for x in res if x['agent'] == 'train']
    f = lambda L: f"n {len(L)} median {statistics.median(L) if L else '-'} >=13 {sum(l >= 13 for l in L)} >=14 {sum(l >= 14 for l in L)} ({(sum(l >= 14 for l in L) / len(L) * 100 if L else 0):.0f}%) >=20 {sum(l >= 20 for l in L)}"
    print('  field final buys:', f(lefts)); print('  train final buys:', f(tr))
