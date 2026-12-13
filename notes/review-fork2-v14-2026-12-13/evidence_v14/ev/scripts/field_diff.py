"""Per-order differences between field_silent v13 and v14 outcomes (20 steps left), and, for each move, whether the
target listings were bought by a passing run (ACC) or only by failing runs (FAILORD) of the same task.
Run in a replay work directory after field_silent.py: python3 -I field_diff.py RACE"""
import sys
sys.dont_write_bytecode = True
import collections, pickle
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
race = int(sys.argv[1])
EPS = pickle.load(open(f'eps{race}.pkl', 'rb'))
ACC = collections.defaultdict(set); FAIL = collections.defaultdict(set); NPASS = collections.Counter()
for e in EPS:
    b = e['body']
    if not b or b['termination_code'] != 'placed_order':
        continue
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None:
        continue
    cart = set(E.cart_at(calls, k))
    (ACC if b['passed'] else FAIL)[b['task_id']] |= cart
    NPASS[b['task_id']] += bool(b['passed'])
key = lambda x: (x[2][0], x[2][1], x[2][2])
v13 = {key(x): x for x in pickle.load(open(f'field_silent{race}_v13.pkl', 'rb'))}
v14 = {key(x): x for x in pickle.load(open(f'field_silent{race}_v14.pkl', 'rb'))}
print(f'race {race}: non-silent outcomes at 20 steps v13 {len(v13)}, v14 {len(v14)}; only in v14: {sorted(set(v14) - set(v13))}')
for k in sorted(set(v13) | set(v14)):
    a, b = v13.get(k), v14.get(k)
    la, lb = (a[1] if a else 'silent'), (b[1] if b else 'silent')
    if la == lb and (a and b and a[2][4] == b[2][4]):
        continue
    x = a or b
    passed = x[0]
    info = x[2][4]
    tgt = ''
    if info and info[1]:
        new = set(info[1]) - set(info[0])
        tgt = '; targets ' + ', '.join(f"{i}: {'ACC' if i in ACC[k[0]] else ''}{'FAIL' if i in FAIL[k[0]] else ''}{'' if i in ACC[k[0]] or i in FAIL[k[0]] else 'unbought'}" for i in sorted(new))
    print(f"  {'PASS' if passed else 'FAIL'} {k} left={x[2][3]}: v13 {la} -> v14 {lb}{tgt} (task passing runs {NPASS[k[0]]})")
